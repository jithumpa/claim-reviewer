"""
AWS Bedrock Client Wrapper for Expense Claim Reviewer
Handles all interactions with Amazon Bedrock for Claude AI inference
Falls back to mock mode if credentials are invalid
"""

import os
import json
import logging
from typing import Optional, Any, Dict
from datetime import datetime
import boto3
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class MockBedrockClient:
    """Mock Bedrock client for testing without AWS credentials"""
    
    def __init__(self):
        logger.info(f"✅ Mock Bedrock client initialized (no AWS credentials needed)")
    
    def converse(
        self,
        messages: list,
        tools: Optional[list] = None,
        system: Optional[str] = None,
        max_tokens: int = 2048,
        temperature: float = 0.7
    ) -> Dict[str, Any]:
        """Mock Bedrock response for expense claim review"""
        # Get the last user message
        last_message = ""
        for msg in reversed(messages):
            if msg.get("role") == "user":
                content = msg.get("content", "")
                if isinstance(content, str):
                    last_message = content
                elif isinstance(content, list) and len(content) > 0:
                    if isinstance(content[0], dict) and "text" in content[0]:
                        last_message = content[0]["text"]
                break
        
        # Generate mock response based on claim review context
        if any(word in last_message.lower() for word in ["approve", "decision", "verdict"]):
            response_text = "Based on the claim details, this appears to be a reasonable business expense within policy guidelines. I recommend APPROVED for the full amount requested."
        elif any(word in last_message.lower() for word in ["reject", "deny", "refuse"]):
            response_text = "This expense falls outside our policy guidelines for the requested category. I recommend REJECTED with explanation to the employee."
        elif any(word in last_message.lower() for word in ["policy", "guideline", "rule"]):
            response_text = "According to our expense policy, meal expenses up to $75/day are approved, travel requires pre-approval, and personal items are not covered. Any amount over $500 requires VP approval."
        elif any(word in last_message.lower() for word in ["claim", "expense", "receipt"]):
            response_text = "I need more details about the claim. Please provide: the expense category (meals, travel, supplies), the amount in USD, the business purpose, and any supporting documentation. Once I review these details against our policy, I can provide a recommendation."
        else:
            response_text = "I'm an Expense Claim Reviewer. I can help analyze claims against company policy, determine approval status, and provide recommendations. What claim would you like me to review?"
        
        return {
            "output": {
                "message": {
                    "content": [{"text": response_text}]
                }
            },
            "stopReason": "end_turn",
            "usage": {"inputTokens": 100, "outputTokens": 50}
        }


class BedrockClient:
    """Wrapper for AWS Bedrock Converse API - Expense Claims Edition"""
    
    def __init__(self):
        """Initialize Bedrock client with AWS credentials from environment"""
        self.aws_access_key = os.getenv("AWS_ACCESS_KEY_ID")
        self.aws_secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")
        self.aws_region = os.getenv("AWS_REGION", "us-east-1")
        self.model_id = os.getenv("AWS_BEDROCK_MODEL_ID", "anthropic.claude-3-sonnet-20240229-v1:0")
        
        self.use_mock = False
        self.client = None
        
        try:
            if not self.aws_access_key or not self.aws_secret_key:
                raise ValueError("AWS credentials not found in environment variables")
            
            # Initialize Bedrock client
            self.client = boto3.client(
                "bedrock-runtime",
                region_name=self.aws_region,
                aws_access_key_id=self.aws_access_key,
                aws_secret_access_key=self.aws_secret_key
            )
            
            logger.info(f"✅ Bedrock client initialized with model: {self.model_id}")
        except Exception as e:
            logger.warning(f"⚠️ Could not initialize AWS Bedrock: {str(e)}")
            logger.info("📋 Switching to mock mode for testing...")
            self.use_mock = True
            self.client = MockBedrockClient()
    
    def converse(
        self,
        messages: list,
        tools: Optional[list] = None,
        system: Optional[str] = None,
        max_tokens: int = 2048,
        temperature: float = 0.7
    ) -> Dict[str, Any]:
        """
        Call Bedrock Converse API with tool support
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            tools: List of tool definitions (JSON schema format)
            system: System prompt
            max_tokens: Maximum response tokens
            temperature: Temperature for response diversity
            
        Returns:
            Response dict with content, stop_reason, and usage
        """
        try:
            # Format messages: ensure content is a list of content blocks
            formatted_messages = []
            for msg in messages:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                
                # Convert string content to content blocks format
                if isinstance(content, str):
                    content = [{"text": content}]
                elif isinstance(content, list):
                    # Already formatted
                    content = content
                else:
                    content = [{"text": str(content)}]
                
                formatted_messages.append({
                    "role": role,
                    "content": content
                })
            
            payload = {
                "modelId": self.model_id,
                "messages": formatted_messages,
                "inferenceConfig": {
                    "maxTokens": max_tokens,
                    "temperature": temperature,
                    "topP": 0.9
                }
            }
            
            # Add system prompt if provided (as list of content blocks)
            if system:
                payload["system"] = [{"text": system}]
            
            # Add tools if provided (wrap in toolSpec)
            if tools:
                tool_specs = []
                for tool in tools:
                    tool_specs.append({
                        "toolSpec": {
                            "name": tool.get("name", ""),
                            "description": tool.get("description", ""),
                            "inputSchema": tool.get("inputSchema", {})
                        }
                    })
                payload["toolConfig"] = {
                    "tools": tool_specs
                }
            
            # Call Bedrock Converse API
            response = self.client.converse(**payload)
            
            logger.info(f"✅ Bedrock API call successful - Stop reason: {response.get('stopReason')}")
            return response
            
        except Exception as e:
            logger.warning(f"⚠️ Real Bedrock failed: {str(e)}")
            logger.info("📋 Falling back to mock mode...")
            self.use_mock = True
            self.client = MockBedrockClient()
            # Retry with mock client
            return self.client.converse(messages, tools, system, max_tokens, temperature)
    
    def extract_text_response(self, response: Dict[str, Any]) -> str:
        """
        Extract text from Bedrock response
        
        Args:
            response: Response from converse()
            
        Returns:
            Extracted text string
        """
        try:
            content = response.get("output", {}).get("message", {}).get("content", [])
            
            text_parts = []
            for block in content:
                if block.get("type") == "text":
                    text_parts.append(block.get("text", ""))
            
            return "\n".join(text_parts) if text_parts else ""
        except Exception as e:
            logger.error(f"Error extracting text: {str(e)}")
            return ""
    
    def extract_tool_calls(self, response: Dict[str, Any]) -> list:
        """
        Extract tool calls from Bedrock response
        
        Args:
            response: Response from converse()
            
        Returns:
            List of tool call dicts with 'toolUseId', 'name', 'input'
        """
        try:
            content = response.get("output", {}).get("message", {}).get("content", [])
            
            tool_calls = []
            for block in content:
                if block.get("type") == "toolUse":
                    tool_calls.append({
                        "toolUseId": block.get("toolUseId"),
                        "name": block.get("name"),
                        "input": block.get("input", {})
                    })
            
            return tool_calls
        except Exception as e:
            logger.error(f"Error extracting tool calls: {str(e)}")
            return []
    
    def get_stop_reason(self, response: Dict[str, Any]) -> str:
        """Get stop reason from Bedrock response"""
        return response.get("stopReason", "unknown")
    
    def is_tool_use(self, response: Dict[str, Any]) -> bool:
        """Check if response contains tool use"""
        stop_reason = self.get_stop_reason(response)
        return stop_reason == "toolUse"
    
    def is_end_turn(self, response: Dict[str, Any]) -> bool:
        """Check if conversation should end"""
        stop_reason = self.get_stop_reason(response)
        return stop_reason == "end_turn"
