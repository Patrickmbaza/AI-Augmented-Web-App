#!/bin/bash
# Compile C++ module properly

echo "🔧 Compiling C++ NLP module..."

# Get Python include path
PYTHON_INCLUDE=$(python3 -c "import sysconfig; print(sysconfig.get_path('include'))")
PYBIND11_INCLUDE=$(python3 -c "import pybind11; print(pybind11.get_include())")

# Get extension suffix
EXT_SUFFIX=$(python3 -c "import sysconfig; print(sysconfig.get_config_var('EXT_SUFFIX'))")

echo "Python include: $PYTHON_INCLUDE"
echo "Pybind11 include: $PYBIND11_INCLUDE"
echo "Extension suffix: $EXT_SUFFIX"

# Clean up old modules
rm -f _cpp_native*.so cpp_analyzer*.so 2>/dev/null

echo "Compiling cpp_analyzer.cpp to _cpp_native$EXT_SUFFIX..."

# Compile with C++14
g++ -O3 -Wall -shared -std=c++14 -fPIC \
    -I"$PYTHON_INCLUDE" \
    -I"$PYBIND11_INCLUDE" \
    cpp_analyzer.cpp \
    -o "_cpp_native$EXT_SUFFIX"

if [ $? -eq 0 ]; then
    echo "✅ C++ module compiled: _cpp_native$EXT_SUFFIX"
    
    # Test the module
    echo ""
    echo "🧪 Testing C++ module..."
    python3 -c "
try:
    import _cpp_native
    print('✅ Module imported successfully')
    a = _cpp_native.TextAnalyzer()
    print('✅ TextAnalyzer class created')
    
    # Test sentiment
    sentiment = a.analyze_sentiment('I love AI and machine learning!')
    print(f'Sentiment test: {sentiment:.3f}')
    
    # Test word count
    words = a.word_count('Hello world this is a test')
    print(f'Word count test: {words}')
    
    # Test char count
    chars = a.char_count('Hello')
    print(f'Char count test: {chars}')
    
    print('✅ All C++ tests passed!')
    
except Exception as e:
    print(f'❌ C++ test failed: {e}')
    import traceback
    traceback.print_exc()
"
else
    echo "❌ Compilation failed"
fi
