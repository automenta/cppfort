import lit.formats
from lit.llvm import llvm_config
import os

config.name = 'CCEK MLIR Tests'
config.test_format = lit.formats.ShTest(not llvm_config.use_lit_shell)

config.suffixes = ['.mlir']
config.test_source_root = os.path.dirname(__file__)
config.test_exec_root = os.path.join(config.mlir_obj_root, 'test')

config.substitutions.append(('%PATH%', config.environment['PATH']))
config.substitutions.append(('%mlir_src_root%', config.mlir_src_root))
config.substitutions.append(('%mlir_obj_root%', config.mlir_obj_root))
config.substitutions.append(('%mlir_lib_dir%', config.mlir_lib_dir))

llvm_config.use_default_substitutions()

# Add MLIR tools
tool_dirs = [config.mlir_tools_dir]
config.substitutions.append(('%mlir_opt', os.path.join(config.mlir_tools_dir, 'mlir-opt')))
config.substitutions.append(('%mlir_translate', os.path.join(config.mlir_tools_dir, 'mlir-translate')))

# Test rules
def build_test_name(path):
  return path[:-5]  # .mlir -> name

config.test_exec_root = os.path.join(config.test_exec_root, 'lit')
