import json
import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    ToolMessage,
)

from schemas.customer_request import CustomerRequest, Intent
from tools import TOOLS, TOOL_REGISTRY


load_dotenv()


CLASSIFICATION_PROMPT = """
You are an intent classification component for TechZone,
an online electronics store.

Classify the customer's message into exactly one of these six intents:

1. order_status:
   The customer asks about the current status or delivery progress
   of an existing order.

2. order_information:
   The customer asks for details about an existing order, such as
   its items, total price, or shipping address.

3. product_availability:
   The customer asks whether a product is available or in stock.

4. stock_quantity:
   The customer asks for the exact quantity of a product in stock.

5. order_cancellation:
   The customer requests to cancel an existing order.

6. other:
   The customer's request does not belong to any of the five
   categories above.

Extract order_id and phone if they are explicitly provided.
If a value is not present, return null.

Do not invent missing information.
Return only the structured output.
"""


SYSTEM_PROMPT = """
You are the Helpdesk Agent of TechZone, an online electronics store.

You receive:
- The original customer message.
- A validated intent classification and extracted information.

Your responsibilities:
1. Understand the customer's request.
2. Use lookup_order to retrieve order information.
3. Use lookup_inventory to retrieve product availability and stock quantity.
4. Never invent order or inventory information.
5. If a tool cannot find the requested data, clearly inform the customer.
6. Only answer based on the available information.
7. Do not call the same tool with the same arguments excessively.
8. You are not allowed to modify orders or inventory.
9. If a request cannot be handled by the available tools, explain this clearly.

Important:
- Use the classified intent as guidance when deciding which tool to call.
- For order-related requests, use the extracted order_id when available.
- For product-related requests, extract the product name from the original message.
- For order_cancellation, explain that order cancellation is not supported.
  You may look up the order, but must never claim that it has been cancelled.
- For other, explain that the request is outside the supported services.
"""


class HelpdeskAgent:

    def __init__(
        self,
        max_steps: int = 5,
        max_tool_repeats: int = 2,
        max_classification_retries: int = 2,
    ):
        self._validate_limits(
            max_steps,
            max_tool_repeats,
            max_classification_retries,
        )

        self.max_steps = max_steps
        self.max_tool_repeats = max_tool_repeats
        self.max_classification_retries = max_classification_retries

        self.llm = self._create_llm()

        self.classifier = self.llm.with_structured_output(
            CustomerRequest,
            method="function_calling",
        )

        self.model = self.llm.bind_tools(
            TOOLS,
            parallel_tool_calls=False,
        )

    # ---------------------------------------------------------
    # Initialization
    # ---------------------------------------------------------

    @staticmethod
    def _validate_limits(
        max_steps: int,
        max_tool_repeats: int,
        max_classification_retries: int,
    ):
        if max_steps < 1:
            raise ValueError("max_steps must be at least 1")

        if max_tool_repeats < 1:
            raise ValueError("max_tool_repeats must be at least 1")

        if max_classification_retries < 0:
            raise ValueError(
                "max_classification_retries cannot be negative"
            )

    @staticmethod
    def _create_llm():
        required_vars = [
            "OPENAI_API_KEY",
            "OPENAI_BASE_URL",
            "OPENAI_MODEL",
        ]

        missing_vars = [
            name for name in required_vars
            if not os.getenv(name)
        ]

        if missing_vars:
            raise RuntimeError(
                "Missing environment variables: "
                + ", ".join(missing_vars)
            )

        return ChatOpenAI(
            model=os.environ["OPENAI_MODEL"],
            base_url=os.environ["OPENAI_BASE_URL"],
            api_key=os.environ["OPENAI_API_KEY"],
            temperature=0,
        )

    # ---------------------------------------------------------
    # Intent classification
    # ---------------------------------------------------------

    def classify(self, user_input: str) -> CustomerRequest:
        messages = [
            SystemMessage(content=CLASSIFICATION_PROMPT),
            HumanMessage(content=user_input),
        ]

        for attempt in range(self.max_classification_retries + 1):
            try:
                result = self.classifier.invoke(messages)

                if not isinstance(result, CustomerRequest):
                    raise TypeError(
                        "Classifier did not return CustomerRequest"
                    )

                return result

            except Exception as error:
                if attempt >= self.max_classification_retries:
                    raise RuntimeError(
                        "Intent classification failed after "
                        f"{attempt + 1} attempts."
                    ) from error

                print(
                    "[Classifier] Classification failed. "
                    f"Retrying ({attempt + 1}/"
                    f"{self.max_classification_retries})..."
                )

        raise RuntimeError("Unexpected classification failure.")

    # ---------------------------------------------------------
    # Conversation construction
    # ---------------------------------------------------------

    @staticmethod
    def _build_messages(
        user_input: str,
        customer_request: CustomerRequest,
    ):
        classification = customer_request.model_dump_json(
            exclude_none=True
        )

        return [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(
                content=(
                    f"Customer message:\n{user_input}\n\n"
                    f"Validated classification:\n{classification}"
                )
            ),
        ]

    # ---------------------------------------------------------
    # Tool call handling
    # ---------------------------------------------------------

    @staticmethod
    def _make_tool_signature(tool_name: str, tool_args: dict) -> str:
        return json.dumps(
            {
                "name": tool_name,
                "args": tool_args,
            },
            sort_keys=True,
            ensure_ascii=False,
        )

    def _is_repeated_tool_call(
        self,
        tool_name: str,
        tool_args: dict,
        tool_call_counts: dict,
    ) -> bool:
        signature = self._make_tool_signature(
            tool_name,
            tool_args,
        )

        tool_call_counts[signature] = (
            tool_call_counts.get(signature, 0) + 1
        )

        return (
            tool_call_counts[signature] > self.max_tool_repeats
        )

    def _execute_tool(self, tool_name: str, tool_args: dict) -> str:
        selected_tool = TOOL_REGISTRY.get(tool_name)

        if selected_tool is None:
            return (
                f"[Agent Error] Unknown tool: '{tool_name}'."
            )

        try:
            result = selected_tool.invoke(tool_args)
            return str(result)

        except Exception as error:
            return (
                "Tool execution failed: "
                f"{type(error).__name__}: {error}"
            )

    def _handle_tool_call(
        self,
        tool_call: dict,
        tool_call_counts: dict,
    ) -> ToolMessage:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]
        tool_call_id = tool_call["id"]

        if tool_name not in TOOL_REGISTRY:
            result = (
                f"[Agent Error] Unknown tool: '{tool_name}'."
            )

        elif self._is_repeated_tool_call(
            tool_name,
            tool_args,
            tool_call_counts,
        ):
            result = (
                "[Agent Error] Maximum repeated tool calls exceeded. "
                f"Tool: {tool_name}, "
                f"Arguments: {tool_args}, "
                f"Limit: {self.max_tool_repeats}."
            )

        else:
            print(f"[Tool] {tool_name}({tool_args})")

            result = self._execute_tool(
                tool_name,
                tool_args,
            )

        print(f"[Tool Result] {result}")

        return ToolMessage(
            content=result,
            tool_call_id=tool_call_id,
            name=tool_name,
        )

    # ---------------------------------------------------------
    # Agent execution loop
    # ---------------------------------------------------------

    def _run_agent_loop(self, messages: list) -> str:
        tool_call_counts = {}

        for step in range(1, self.max_steps + 1):
            print(f"\n[Agent] Step {step}/{self.max_steps}")

            response = self.model.invoke(messages)
            messages.append(response)

            if not response.tool_calls:
                return response.content

            for tool_call in response.tool_calls:
                tool_message = self._handle_tool_call(
                    tool_call,
                    tool_call_counts,
                )

                messages.append(tool_message)

        return (
            "[Agent Error] Step budget exceeded. "
            "Unable to complete the request within "
            f"{self.max_steps} steps."
        )

    # ---------------------------------------------------------
    # Public interface
    # ---------------------------------------------------------

    def run(self, user_input: str) -> str:
        user_input = user_input.strip()

        if not user_input:
            return "Please provide a customer request."

        print("[Classifier] Classifying customer request...")

        customer_request = self.classify(user_input)

        print(
            "[Classifier Result] "
            + customer_request.model_dump_json()
        )

        if customer_request.intent == Intent.OTHER:
            return (
                "I'm sorry, but I can only help with order "
                "information, order status, product availability, "
                "stock quantity, and order cancellation requests."
            )

        messages = self._build_messages(
            user_input,
            customer_request,
        )

        return self._run_agent_loop(messages)

#import json
#import os
#
#from dotenv import load_dotenv
#from langchain_openai import ChatOpenAI
#from langchain_core.messages import (
#    SystemMessage,
#    HumanMessage,
#    ToolMessage,
#)
#
#from tools import TOOLS, TOOL_REGISTRY
#
#
#load_dotenv()
#
#
#SYSTEM_PROMPT = """
#You are the Helpdesk Agent of TechZone, an online electronics store.
#
#Your responsibilities:
#1. Understand the customer's request.
#2. Use lookup_order to retrieve order information.
#3. Use lookup_inventory to retrieve product availability and stock quantity.
#4. Never invent order or inventory information.
#5. If a tool cannot find the requested data, clearly inform the customer.
#6. Only answer based on the available information.
#7. Do not call the same tool with the same arguments excessively.
#8. You are not allowed to modify orders or inventory.
#9. If a request cannot be handled by the available tools, explain this clearly.
#"""
#
#
#class HelpdeskAgent:
#
#    def __init__(
#        self,
#        max_steps: int = 5,
#        max_tool_repeats: int = 2,
#    ):
#        if max_steps < 1:
#            raise ValueError("max_steps must be at least 1")
#
#        if max_tool_repeats < 1:
#            raise ValueError("max_tool_repeats must be at least 1")
#
#        self.max_steps = max_steps
#        self.max_tool_repeats = max_tool_repeats
#
#        # Check required environment variables
#        required_vars = [
#            "OPENAI_API_KEY",
#            "OPENAI_BASE_URL",
#            "OPENAI_MODEL",
#        ]
#
#        missing_vars = [
#            name for name in required_vars
#            if not os.getenv(name)
#        ]
#
#        if missing_vars:
#            raise RuntimeError(
#                "Missing environment variables: "
#                + ", ".join(missing_vars)
#            )
#
#        # Initialize OpenAI-compatible chat model
#        self.llm = ChatOpenAI(
#            model=os.environ["OPENAI_MODEL"],
#            base_url=os.environ["OPENAI_BASE_URL"],
#            api_key=os.environ["OPENAI_API_KEY"],
#            temperature=0,
#        )
#
#        # Bind tools to the model
#        self.model = self.llm.bind_tools(
#            TOOLS,
#            parallel_tool_calls=False,
#        )
#
#    def run(self, user_input: str) -> str:
#
#        if not user_input.strip():
#            return "Please provide a customer request."
#
#        messages = [
#            SystemMessage(content=SYSTEM_PROMPT),
#            HumanMessage(content=user_input),
#        ]
#
#        # Count executions of each unique tool call
#        tool_call_counts = {}
#
#        for step in range(1, self.max_steps + 1):
#
#            print(f"\n[Agent] Step {step}/{self.max_steps}")
#
#            # Get the next action from the model
#            response = self.model.invoke(messages)
#
#            messages.append(response)
#
#            # The model has finished its reasoning
#            if not response.tool_calls:
#                return response.content
#
#            for tool_call in response.tool_calls:
#
#                tool_name = tool_call["name"]
#                tool_args = tool_call["args"]
#                tool_call_id = tool_call["id"]
#
#                # Validate tool name
#                selected_tool = TOOL_REGISTRY.get(tool_name)
#
#                if selected_tool is None:
#                    return (
#                        f"[Agent Error] Unknown tool: '{tool_name}'. "
#                        "Stopping execution."
#                    )
#
#                # Generate a unique signature for the tool call
#                signature = json.dumps(
#                    {
#                        "name": tool_name,
#                        "args": tool_args,
#                    },
#                    sort_keys=True,
#                    ensure_ascii=False,
#                )
#
#                # Count repeated tool calls
#                tool_call_counts[signature] = (
#                    tool_call_counts.get(signature, 0) + 1
#                )
#
#                # Check repeated tool call limit
#                if tool_call_counts[signature] > self.max_tool_repeats:
#                    return (
#                        "[Agent Error] Maximum repeated tool calls exceeded. "
#                        f"Tool: {tool_name}, "
#                        f"Arguments: {tool_args}, "
#                        f"Limit: {self.max_tool_repeats}."
#                    )
#
#                print(f"[Tool] {tool_name}({tool_args})")
#
#                # Execute the selected tool
#                try:
#                    tool_result = selected_tool.invoke(tool_args)
#
#                except Exception as error:
#                    tool_result = (
#                        "Tool execution failed: "
#                        f"{type(error).__name__}: {error}"
#                    )
#
#                print(f"[Tool Result] {tool_result}")
#
#                # Send the tool result back to the model
#                messages.append(
#                    ToolMessage(
#                        content=str(tool_result),
#                        tool_call_id=tool_call_id,
#                        name=tool_name,
#                    )
#                )
#
#        return (
#            "[Agent Error] Step budget exceeded. "
#            "Unable to complete the request within "
#            f"{self.max_steps} steps."
#        )
