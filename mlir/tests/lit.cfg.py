import os
import lit.formats
from lit.llvm import llvm_config

config.name = 'CCEK MLIR Tests'
config.test_format = lit.formats.ShTest(not llvm_config.use_lit_shell)

config.test_source_root = os.path.dirname(__file__)
config.test_exec_root = os.path.join(config.ccex_obj_root, 'test')

config.substitutions.append(('%PATH%', config.environment['PATH']))
config.substitutions.append(('%shlibext', config.llvm_shlib_ext))
config.substitutions.append(('%plugindir', config.llvm_shlib_dir))

llvm_config.use_default_substitutions(llvm_config.add_default_substitutions)

# For ccek-opt
config.substitutions.append(('%ccek_opt', os.path.join(config.mlir_tools_dir, 'ccek-opt')))

# Tests for x402/MCP lowering
test_inputs = [
    os.path.join(config.test_source_root, 'x402-lowering.mlir'),
    os.path.join(config.test_source_root, 'mcp-lowering.mlir')
]

# Add lit tests for features
