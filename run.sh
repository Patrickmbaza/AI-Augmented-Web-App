# 1. Compile C++ module
./compile.sh

# 2. Test Python wrapper
python3 -c "
from cpp_analyzer import CppTextAnalyzer
analyzer = CppTextAnalyzer()
result = analyzer.analyze('Artificial intelligence is amazing and wonderful!')
print(f'Mode: {result[\"mode\"]}')
print(f'Sentiment: {result[\"sentiment\"]:.3f}')
print(f'Words: {result[\"word_count\"]}')
"

# 3. Run the application
python3 main.py