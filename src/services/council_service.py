"""
Council Service - Orchestrates the LLM Council workflow.
"""

import asyncio, uuid, random, string
from typing import List, Dict, Optional
from datetime import datetime

from src.models import (
    LLMResponse, AnonymizedResponse, ReviewRanking,
    CouncilSession, WorkflowStage, ChairmanRequest, ChairmanResponse
)
from src.prompts import (
    SYSTEME_PROMPT_STAGE1,
    REVIEW_PROMPT_STAGE2, SYNTHESIS_PROMPT_STAGE2,
    SYNTHESIS_PROMPT_STAGE3, SYSTEME_PROMPT_STAGE3
)
from src.services import ollama_service
from src.config import settings, get_council_members


class CouncilService:
    """Service for orchestrating the LLM Council workflow."""
    
    def __init__(self):
        self.ollama = ollama_service
        self.sessions: Dict[str, CouncilSession] = {}
    
    def _generate_session_id(self) -> str:
        """Generate a unique session ID."""
        return str(uuid.uuid4())[:8]
    
    def _anonymize_responses(self, responses: List[LLMResponse]) -> List[AnonymizedResponse]:
        """Anonymize responses for the review stage."""
        labels = list(string.ascii_uppercase)
        anonymized = []
        
        # Shuffle the order to prevent position bias
        shuffled_responses = responses.copy()
        random.shuffle(shuffled_responses)
        
        for i, response in enumerate(shuffled_responses):
            anonymized.append(AnonymizedResponse(
                anonymous_id=f"Response {labels[i]}",
                response=response.response
            ))
        
        return anonymized
    
    async def stage1_first_opinions(
        self,
        session: CouncilSession
    ) -> List[LLMResponse]:
        """
        Stage 1: Each LLM generates an independent response to the query.
        """
        session.stage = WorkflowStage.FIRST_OPINIONS
        council_members = get_council_members()
        
        system_prompt = SYSTEME_PROMPT_STAGE1
        
        async def get_response(member) -> Optional[LLMResponse]:
            try:
                response_text, latency_ms, token_count = await self.ollama.generate(
                    model=member.model_name,
                    prompt=session.query,
                    system_prompt=system_prompt
                )
                
                return LLMResponse(
                    model_id=f"{member.model_name}_{uuid.uuid4().hex[:4]}",
                    model_name=member.model_name,
                    response=response_text,
                    latency_ms=latency_ms,
                    token_count=token_count
                )
            except Exception as e:
                print(f"Error getting response from {member.model_name}: {e}")
                return None
        
        # Run all council members in parallel
        tasks = [get_response(member) for member in council_members]
        results = await asyncio.gather(*tasks)
        
        # Filter out failed responses
        responses = [r for r in results if r is not None]
        session.responses = responses
        
        return responses
    
    async def stage2_review_ranking(
        self,
        session: CouncilSession
    ) -> List[ReviewRanking]:
        """
        Stage 2: Each LLM reviews and ranks the other responses.
        """
        session.stage = WorkflowStage.REVIEW_RANKING
        
        # Anonymize responses
        session.anonymized_responses = self._anonymize_responses(session.responses)
        
        # Create the review prompt
        responses_text = "\n\n".join([
            f"=== {r.anonymous_id} ===\n{r.response}"
            for r in session.anonymized_responses
        ])
        
        review_prompt = REVIEW_PROMPT_STAGE2.format(
            session_query=session.query,
            responses_text=responses_text
        )
        system_prompt = SYNTHESIS_PROMPT_STAGE2

        council_members = get_council_members()
        
        async def get_review(member) -> Optional[ReviewRanking]:
            try:
                response_text, latency_ms, _ = await self.ollama.generate(
                    model=member.model_name,
                    prompt=review_prompt,
                    system_prompt=system_prompt
                )
                
                # Parse rankings from response
                rankings = {}
                
                # Try to extract actual rankings from text
                lines = response_text.split('\n')
                assigned_rank = 1
                assigned_responses = set()
                
                for line in lines:
                    for anon_resp in session.anonymized_responses:
                        letter = anon_resp.anonymous_id.split()[-1]  # Get "A", "B", "C"
                        # Check if this line mentions this response (e.g., "1. Response A" or "1. A -")
                        if anon_resp.anonymous_id not in assigned_responses:
                            if (f"{assigned_rank}." in line or f"{assigned_rank})" in line) and (letter in line or anon_resp.anonymous_id in line):
                                rankings[anon_resp.anonymous_id] = assigned_rank
                                assigned_responses.add(anon_resp.anonymous_id)
                                assigned_rank += 1
                                break
                
                # Fill in any missing rankings with remaining positions
                for i, anon_resp in enumerate(session.anonymized_responses):
                    if anon_resp.anonymous_id not in rankings:
                        rankings[anon_resp.anonymous_id] = assigned_rank
                        assigned_rank += 1
                
                return ReviewRanking(
                    reviewer_model=member.model_name,
                    rankings=rankings,
                    reasoning=response_text,
                    latency_ms=latency_ms
                )
            except Exception as e:
                print(f"Error getting review from {member.model_name}: {e}")
                return None
        
        # Run all reviews in parallel
        tasks = [get_review(member) for member in council_members]
        results = await asyncio.gather(*tasks)
        
        reviews = [r for r in results if r is not None]
        session.reviews = reviews
        
        return reviews
    
    async def stage3_chairman_synthesis(
        self,
        session: CouncilSession
    ) -> ChairmanResponse:
        """
        Stage 3: The Chairman synthesizes all responses into a final answer.
        """
        session.stage = WorkflowStage.CHAIRMAN_SYNTHESIS
        
        chairman_request = ChairmanRequest(
            original_query=session.query,
            responses=session.responses,
            reviews=session.reviews
        )
        
        chairman_response = await self._local_chairman_synthesis(chairman_request)
    
        session.chairman_response = chairman_response
        session.stage = WorkflowStage.COMPLETED
        session.completed_at = datetime.now()
        
        # Calculate total latency
        total_latency = sum(r.latency_ms for r in session.responses)
        total_latency += sum(r.latency_ms for r in session.reviews)
        total_latency += chairman_response.latency_ms
        session.total_latency_ms = total_latency
        
        return chairman_response
    
    async def _local_chairman_synthesis(
        self,
        request: ChairmanRequest
    ) -> ChairmanResponse:
        """Local fallback for chairman synthesis."""
        
        # Build synthesis prompt
        responses_text = "\n\n".join([
            f"=== {r.model_name} ===\n{r.response}"
            for r in request.responses
        ])
        
        reviews_text = ""
        if request.reviews:
            reviews_text = "\n\n".join([
                f"=== Review by {r.reviewer_model} ===\n{r.reasoning}"
                for r in request.reviews
            ])
        
        synthesis_prompt = SYNTHESIS_PROMPT_STAGE3.format(
            original_query=request.original_query,
            responses_text=responses_text,
            reviews_text=reviews_text if reviews_text else "No reviews available."
        )
        system_prompt = SYSTEME_PROMPT_STAGE3

        response_text, latency_ms, _ = await self.ollama.generate(
            model=settings.chairman_model,
            prompt=synthesis_prompt,
            system_prompt=system_prompt
        )
        
        # Parse the response
        final_answer = response_text
        summary = "Synthesis completed by local chairman."
        
        if "FINAL ANSWER:" in response_text:
            parts = response_text.split("SYNTHESIS SUMMARY:")
            final_answer = parts[0].replace("FINAL ANSWER:", "").strip()
            if len(parts) > 1:
                summary = parts[1].strip()
        
        return ChairmanResponse(
            final_answer=final_answer,
            summary=summary,
            model_name=settings.chairman_model,
            latency_ms=latency_ms
        )
    
    async def run_full_council(
        self,
        query: str,
        include_review: bool = True
    ) -> CouncilSession:
        """
        Run the complete council workflow for a query.
        """
        
        # Create session
        session = CouncilSession(
            session_id=self._generate_session_id(),
            query=query
        )
        self.sessions[session.session_id] = session
        
        # Stage 1: First Opinions
        await self.stage1_first_opinions(session)
        
        if not session.responses:
            raise Exception("No responses received from council members")
        
        # Stage 2: Review & Ranking
        if include_review and len(session.responses) > 1:
            await self.stage2_review_ranking(session)
        
        # Stage 3: Chairman Synthesis
        await self.stage3_chairman_synthesis(session)
        
        return session
    

# Global instance
council_service = CouncilService()
