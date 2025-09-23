
import asyncio
import json
from mcp.session import MCPSession
from mcp.orchestrator import Cpp2Orchestrator

async def main():
    # Load sample delta as regression_id (assuming path works)
    with open('sample_regression_delta.json', 'r') as f:
        delta = json.load(f)
    regression_id = delta['test_name']  # Use test_name as ID

    session = MCPSession("regression_test", cpp2_mode=True)
    orchestrator = Cpp2Orchestrator(session)
    
    try:
        outputs = await orchestrator.run_full_regression_flow(regression_id)
        print("Regression Flow Outputs:")
        print(json.dumps(outputs, indent=2, default=str))
        
        # Persist session for analysis
        session.persist_state(f"session_{regression_id}.json")
        print(f"Session persisted to session_{regression_id}.json")
        
    except Exception as e:
        print(f"Error running flow: {e}")
        import traceback
        traceback.print_exc()