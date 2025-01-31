import analysis_cpp
from transaction_history import Tx, ChainObject

test_analysis = analysis_cpp.TestAnalysis()

tx = Tx(1700000000, [ChainObject("addr1"), ChainObject("addr2")])

test_analysis.process(tx)

# result is currently just a string
result = test_analysis.gen_res()
print("Generated Result:", result)
