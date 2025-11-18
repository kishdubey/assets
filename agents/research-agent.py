"""
Research Agent - Autonomous research and analysis agent
Conducts deep research on topics, synthesizes information, and produces comprehensive reports
"""

import anthropic
import requests
from bs4 import BeautifulSoup
from typing import List, Dict
import json
from dataclasses import dataclass
import time

@dataclass
class ResearchTask:
    topic: str
    depth: str  # "quick", "standard", "comprehensive"
    focus_areas: List[str]
    output_format: str  # "summary", "report", "bullets"

class ResearchAgent:
    def __init__(self, anthropic_api_key: str):
        self.client = anthropic.Anthropic(api_key=anthropic_api_key)
        self.conversation_history = []

    def research(self, task: ResearchTask) -> Dict:
        """
        Main research method that orchestrates the entire research process
        """
        print(f"🔍 Starting research on: {task.topic}")

        # Step 1: Generate research questions
        research_questions = self._generate_research_questions(task)

        # Step 2: Search and gather information
        gathered_info = self._gather_information(research_questions, task)

        # Step 3: Analyze and synthesize
        synthesis = self._synthesize_findings(gathered_info, task)

        # Step 4: Generate final report
        report = self._generate_report(synthesis, task)

        return {
            "topic": task.topic,
            "research_questions": research_questions,
            "findings": synthesis,
            "report": report,
            "sources": gathered_info["sources"]
        }

    def _generate_research_questions(self, task: ResearchTask) -> List[str]:
        """
        Generate specific research questions based on the topic
        """
        prompt = f"""You are a research strategist. Generate specific research questions for the following topic.

Topic: {task.topic}
Depth: {task.depth}
Focus areas: {', '.join(task.focus_areas)}

Generate 5-10 specific research questions that would comprehensively cover this topic.
Each question should be:
- Specific and answerable
- Relevant to the focus areas
- Progressively deeper (start broad, get specific)

Return only the questions as a JSON array."""

        response = self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}]
        )

        # Parse questions from response
        try:
            questions = json.loads(response.content[0].text)
            return questions
        except:
            # Fallback if not JSON
            return response.content[0].text.split('\n')

    def _gather_information(self, questions: List[str], task: ResearchTask) -> Dict:
        """
        Gather information from various sources
        In a production version, this would:
        - Search the web
        - Scrape relevant websites
        - Query databases
        - Access APIs

        For now, we'll use Claude's knowledge + simulated search
        """
        gathered_data = {
            "sources": [],
            "information": []
        }

        for question in questions:
            print(f"  📚 Researching: {question}")

            # Use Claude to answer based on its knowledge
            prompt = f"""Research question: {question}

Context: This is part of research on {task.topic}

Provide a comprehensive answer with:
1. Key facts and data points
2. Different perspectives or approaches
3. Relevant examples or case studies
4. Any caveats or limitations

Be specific and cite general sources where applicable."""

            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=2048,
                messages=[{"role": "user", "content": prompt}]
            )

            answer = response.content[0].text

            gathered_data["information"].append({
                "question": question,
                "answer": answer
            })

            time.sleep(0.5)  # Rate limiting

        return gathered_data

    def _synthesize_findings(self, gathered_info: Dict, task: ResearchTask) -> Dict:
        """
        Synthesize all gathered information into coherent findings
        """
        # Combine all information
        all_info = "\n\n".join([
            f"Q: {item['question']}\nA: {item['answer']}"
            for item in gathered_info["information"]
        ])

        prompt = f"""You are synthesizing research findings on: {task.topic}

Here is all the information gathered:

{all_info}

Synthesize this into:
1. Key findings (5-7 main points)
2. Common themes and patterns
3. Conflicting viewpoints (if any)
4. Gaps in current knowledge
5. Practical implications

Focus on: {', '.join(task.focus_areas)}

Provide a structured synthesis."""

        response = self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=3072,
            messages=[{"role": "user", "content": prompt}]
        )

        return {
            "synthesis": response.content[0].text,
            "raw_info": gathered_info["information"]
        }

    def _generate_report(self, synthesis: Dict, task: ResearchTask) -> str:
        """
        Generate final report in requested format
        """
        if task.output_format == "summary":
            max_tokens = 512
            format_instruction = "Provide a concise 1-paragraph summary"
        elif task.output_format == "bullets":
            max_tokens = 1024
            format_instruction = "Provide key findings as bullet points"
        else:  # report
            max_tokens = 4096
            format_instruction = "Provide a comprehensive report with sections and subsections"

        prompt = f"""Create a final research report on: {task.topic}

Synthesis of findings:
{synthesis['synthesis']}

Format: {format_instruction}

Make it:
- Well-structured and easy to read
- Actionable (include next steps or recommendations)
- Professional
- Comprehensive yet concise"""

        response = self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}]
        )

        return response.content[0].text


# Usage example
if __name__ == "__main__":
    # Initialize agent
    agent = ResearchAgent(anthropic_api_key="your-api-key")

    # Define research task
    task = ResearchTask(
        topic="AI automation for startup operations",
        depth="comprehensive",
        focus_areas=[
            "customer support automation",
            "content generation",
            "data analysis",
            "cost-benefit analysis"
        ],
        output_format="report"
    )

    # Execute research
    result = agent.research(task)

    # Output results
    print("\n" + "="*80)
    print("RESEARCH REPORT")
    print("="*80 + "\n")
    print(result["report"])
    print("\n" + "="*80)
    print(f"Research Questions Explored: {len(result['research_questions'])}")
    print(f"Sources Consulted: {len(result['sources'])}")
    print("="*80)


# Advanced usage: Interactive research
class InteractiveResearchAgent(ResearchAgent):
    """
    Enhanced version that allows follow-up questions and iterative deepening
    """

    def interactive_research(self, initial_topic: str):
        """
        Start an interactive research session
        """
        print(f"🔬 Starting interactive research on: {initial_topic}")

        # Initial research
        task = ResearchTask(
            topic=initial_topic,
            depth="standard",
            focus_areas=["overview", "key concepts", "current state"],
            output_format="summary"
        )

        result = self.research(task)
        print("\n📊 Initial findings:")
        print(result["report"])

        # Allow follow-up questions
        while True:
            follow_up = input("\n❓ Any follow-up questions? (or 'done' to finish): ")

            if follow_up.lower() == 'done':
                break

            # Research the follow-up
            answer = self._deep_dive(follow_up, result)
            print(f"\n💡 Answer: {answer}")

        print("\n✅ Research session complete!")

    def _deep_dive(self, question: str, previous_research: Dict) -> str:
        """
        Deep dive into a specific question based on previous research
        """
        prompt = f"""Previous research summary:
{previous_research['report']}

New question: {question}

Provide a detailed answer building on the previous research."""

        response = self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}]
        )

        return response.content[0].text


# Example specialized research agents

class MarketResearchAgent(ResearchAgent):
    """
    Specialized agent for market research
    """

    def analyze_market(self, market_name: str, company_perspective: str) -> Dict:
        """
        Conduct market research from a specific company's perspective
        """
        task = ResearchTask(
            topic=f"{market_name} market analysis for {company_perspective}",
            depth="comprehensive",
            focus_areas=[
                "market size and growth",
                "key players and competition",
                "customer segments",
                "pricing trends",
                "opportunities and threats"
            ],
            output_format="report"
        )

        result = self.research(task)

        # Add market-specific analysis
        result["market_analysis"] = self._generate_market_analysis(result)

        return result

    def _generate_market_analysis(self, research_result: Dict) -> Dict:
        """
        Generate structured market analysis
        """
        prompt = f"""Based on this market research:

{research_result['report']}

Generate a structured analysis with:
1. TAM/SAM/SOM estimates
2. Competitive landscape (key players, market share)
3. Market trends (growing/declining segments)
4. Entry barriers
5. Opportunities for new entrant

Provide as structured data."""

        response = self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}]
        )

        return response.content[0].text


class CompetitorResearchAgent(ResearchAgent):
    """
    Specialized agent for competitor analysis
    """

    def analyze_competitor(self, competitor_name: str, your_product: str) -> Dict:
        """
        Deep competitor analysis
        """
        task = ResearchTask(
            topic=f"Competitive analysis: {competitor_name} vs {your_product}",
            depth="comprehensive",
            focus_areas=[
                "product features and positioning",
                "pricing strategy",
                "target customers",
                "strengths and weaknesses",
                "go-to-market strategy"
            ],
            output_format="report"
        )

        result = self.research(task)

        # Add competitive positioning
        result["positioning_analysis"] = self._analyze_positioning(
            competitor_name,
            your_product,
            result
        )

        return result

    def _analyze_positioning(self, competitor: str, your_product: str, research: Dict) -> str:
        """
        Analyze how to position against competitor
        """
        prompt = f"""Competitor research:
{research['report']}

Your product: {your_product}
Competitor: {competitor}

Recommend:
1. How to differentiate from this competitor
2. Which customer segments to target that they're missing
3. Pricing strategy relative to them
4. Messaging that highlights your strengths vs their weaknesses"""

        response = self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}]
        )

        return response.content[0].text
