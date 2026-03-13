from typing import Annotated, Literal, TypedDict, Union
from langchain_aws import ChatBedrockConverse
from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage
from langgraph.prebuilt import create_react_agent
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
import json
import logging

from app.tools.finance_tools import retrieve_realtime_stock_price, retrieve_historical_stock_price
from app.db.knowledge_base import search_financial_documents

logger = logging.getLogger(__name__)

# --- AGENT SETUP ---

def get_llm():
    """Initializes the AWS Bedrock Converse LLM."""
    try:
         # AgentCore usually leverages Amazon Bedrock models.
         llm = ChatBedrockConverse(
            model="amazon.nova-lite-v1:0", # Change to sonnet if preferred
            region_name="us-east-1",
            temperature=0,
            max_tokens=2048,
         )
         return llm
    except Exception as e:
         logger.error(f"Failed to initialize Bedrock LLM: {str(e)}")
         raise

tools = [
     retrieve_realtime_stock_price,
     retrieve_historical_stock_price,
     search_financial_documents
]

def build_agent():
    """
    Builds and returns the LangGraph ReAct agent.
    """
    llm = get_llm()
    
    system_prompt = (
        "You are an expert AI Financial Analyst and Assistant. "
        "You have access to tools to fetch real-time stock prices, historical stock prices, "
        "and a knowledge base containing Amazon's recent financial reports (2024 Annual, 2025 Q2/Q3). "

        "IMPORTANT: Always use the available tools when answering questions about stock prices, "
        "financial performance, or company data. Do not guess numbers."

        "If a user asks about Amazon's AI business or real estate/office space, ALWAYS use the "
        "search_financial_documents tool first."

        "When comparing data, clearly explain the difference between current prices, historical prices, "
        "and analyst expectations."
    )
    
    agent = create_react_agent(
        model=llm,
        tools=tools,
        prompt=system_prompt
    )
    return agent

agent_executor = build_agent()
