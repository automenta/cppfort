import os
import re

from lit.formats import LitConfig
from lit.llvm import llvm_config

config.name = 'CCEK MLIR Tests'
config.test_format = LitConfig.RegexFormat(regex=r'^RUN: (.*)$')

# Add test files
test_dir = os.path.dirname(__file__)
for f in os.listdir(test_dir):
  if f.endswith('.mlir'):
    config.add_test(os.path.join(test_dir, f))

# Run lit on lowering
config.substitutions.append(('%ccek-opt', os.path.join(config.mlir_tools_dir, 'ccek-opt')))
config.substitutions.append(('%mlir_lower', '-ccek-lower'))

# Use ccek-opt
config.substitutions.append(('%PATH%', config.environment['PATH']))
config.substitutions.append(('%ccek_opt', 'build/mlir/tools/ccek-opt/ccek-opt'))
config.substitutions.append(('%mlir_opt', 'mlir-opt'))
