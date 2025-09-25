import os
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI  # Fallback to OpenAI if available; adjust as needed
from autonomous_agents.specialization.specialization_detector import SpecializationDetector
from tools.provider_manager import ProviderManager

# Initialize provider manager for quota-aware selection
pm = ProviderManager()
pm.discover()
selected_provider = pm.select_provider()

# Set up LLM based on selected provider (dummy for now; extend for real integration)
if selected_provider == "openai":
    llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0)
elif selected_provider == "groq":
    from langchain_groq import ChatGroq
    llm = ChatGroq(model="llama3-8b-8192", temperature=0)
else:
    # Dummy LLM for testing without API
    from langchain_core.language_models.fake import FakeListLLM
    llm = FakeListLLM(responses=["Sample specialization: Lexer Agent for comment parsing."])

# Prompt for specialization detection on stage1 code
prompt = ChatPromptTemplate.from_template(
    "Analyze this cpp2 stage1 code for agent specialization patterns: {code}\n"
    "Detect potential agent roles for compilation tasks. Output JSON with roles and triggers."
)

# Chain: code input -> prompt -> LLM -> parse -> specialization detector
chain = (
    {"code": RunnablePassthrough()}
    | prompt
    | llm
    | StrOutputParser()
    | SpecializationDetector()  # Integrate autonomous_agents detector
)

# Example usage with a sample stage1 file
if __name__ == "__main__":
    sample_code = """
    // Sample cpp2 stage1 code from src/main/cpp2/stage1/parts/lexer_comments.cpp2
    var comments = parse_comments(source);
    """
    result = chain.invoke(sample_code)
    print("LCEL Lathe Output:", result)
    print(f"Selected Provider: {selected_provider}")