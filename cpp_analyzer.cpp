#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <map>
#include <string>
#include <vector>
#include <algorithm>
#include <sstream>
#include <cctype>
#include <utility>

namespace py = pybind11;

class TextAnalyzer {
public:
    std::map<std::string, float> calculate_keyword_density(const std::string& text) {
        std::map<std::string, int> word_count;
        std::map<std::string, float> density;
        
        std::stringstream ss(text);
        std::string word;
        int total_words = 0;
        
        while (ss >> word) {
            word = clean_word(word);
            if (!word.empty()) {
                word_count[word]++;
                total_words++;
            }
        }
        
        if (total_words > 0) {
            for (const auto& pair : word_count) {
                density[pair.first] = (static_cast<float>(pair.second) / total_words) * 100.0f;
            }
        }
        
        return density;
    }
    
    float analyze_sentiment(const std::string& text) {
        std::vector<std::string> positive_words = {"good", "great", "excellent", "happy", "positive", "wonderful", "awesome", "best", "love", "like", "amazing"};
        std::vector<std::string> negative_words = {"bad", "terrible", "awful", "sad", "negative", "worst", "hate", "dislike", "poor", "horrible"};
        
        std::stringstream ss(text);
        std::string word;
        int positive_count = 0;
        int negative_count = 0;
        int total_words = 0;
        
        while (ss >> word) {
            word = clean_word(word);
            if (!word.empty()) {
                total_words++;
                if (std::find(positive_words.begin(), positive_words.end(), word) != positive_words.end()) {
                    positive_count++;
                }
                if (std::find(negative_words.begin(), negative_words.end(), word) != negative_words.end()) {
                    negative_count++;
                }
            }
        }
        
        if (total_words == 0) return 0.0f;
        
        float score = static_cast<float>(positive_count - negative_count) / total_words;
        return std::max(-1.0f, std::min(1.0f, score));
    }
    
    std::vector<std::pair<std::string, float>> get_top_keywords(const std::string& text, int top_n = 5) {
        auto density = calculate_keyword_density(text);
        std::vector<std::pair<std::string, float>> sorted_density(density.begin(), density.end());
        
        std::sort(sorted_density.begin(), sorted_density.end(),
            [](const std::pair<std::string, float>& a, const std::pair<std::string, float>& b) {
                return a.second > b.second;
            });
        
        if (static_cast<int>(sorted_density.size()) > top_n) {
            sorted_density.resize(top_n);
        }
        
        return sorted_density;
    }
    
    int word_count(const std::string& text) {
        std::stringstream ss(text);
        std::string word;
        int count = 0;
        
        while (ss >> word) {
            word = clean_word(word);
            if (!word.empty()) {
                count++;
            }
        }
        
        return count;
    }
    
    int char_count(const std::string& text) {
        return text.length();
    }
    
private:
    std::string clean_word(std::string word) {
        for (char& c : word) {
            c = std::tolower(static_cast<unsigned char>(c));
        }
        
        std::string result;
        for (char c : word) {
            if (!std::ispunct(static_cast<unsigned char>(c))) {
                result += c;
            }
        }
        
        return result;
    }
};

PYBIND11_MODULE(_cpp_native, m) {
    py::class_<TextAnalyzer>(m, "TextAnalyzer")
        .def(py::init<>())
        .def("calculate_keyword_density", &TextAnalyzer::calculate_keyword_density)
        .def("analyze_sentiment", &TextAnalyzer::analyze_sentiment)
        .def("get_top_keywords", &TextAnalyzer::get_top_keywords)
        .def("word_count", &TextAnalyzer::word_count)
        .def("char_count", &TextAnalyzer::char_count);
}
