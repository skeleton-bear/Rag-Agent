"""
文本处理工具函数 - ✅ 已完成
"""

import re
import hashlib
import unicodedata
from typing import List, Set, Dict, Any
from collections import Counter
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize, sent_tokenize
from nltk.stem import PorterStemmer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

# 下载必要的NLTK数据
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords')


def clean_text(text: str) -> str:
    """清理文本 - ✅ 已完成
    
    Args:
        text: 输入文本
        
    Returns:
        str: 清理后的文本
    """
    if not text:
        return ""
    
    # 移除多余的空白字符
    text = re.sub(r'\s+', ' ', text)
    
    # 移除控制字符，但保留换行符和制表符
    text = ''.join(char for char in text 
                   if unicodedata.category(char)[0] != 'C' or char in '\n\t')
    
    # 移除HTML标签
    text = re.sub(r'<[^>]+>', '', text)
    
    # 移除URLs
    text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
    
    # 移除邮箱
    text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '', text)
    
    # 标准化空格
    text = text.strip()
    
    return text


def extract_keywords(text: str, max_keywords: int = 10, language: str = 'english') -> List[str]:
    """提取关键词 - ✅ 已完成
    
    Args:
        text: 输入文本
        max_keywords: 最大关键词数量
        language: 语言（用于停用词）
        
    Returns:
        List[str]: 关键词列表
    """
    if not text:
        return []
    
    # 清理文本
    cleaned_text = clean_text(text)
    
    # 转换为小写
    text_lower = cleaned_text.lower()
    
    # 分词
    try:
        tokens = word_tokenize(text_lower, language=language)
    except:
        # 如果NLTK语言不支持，使用简单分词
        tokens = re.findall(r'\b\w+\b', text_lower)
    
    # 移除停用词
    try:
        stop_words = set(stopwords.words(language))
    except:
        # 如果语言不支持，使用英语停用词
        stop_words = set(stopwords.words('english'))
    
    # 过滤词汇
    filtered_tokens = [
        token for token in tokens 
        if token not in stop_words 
        and len(token) > 2 
        and token.isalpha()
    ]
    
    # 统计词频
    word_freq = Counter(filtered_tokens)
    
    # 提取高频词作为关键词
    keywords = [word for word, freq in word_freq.most_common(max_keywords)]
    
    return keywords


def calculate_text_similarity(text1: str, text2: str) -> float:
    """计算文本相似度 - ✅ 已完成
    
    Args:
        text1: 文本1
        text2: 文本2
        
    Returns:
        float: 相似度分数 (0-1)
    """
    if not text1 or not text2:
        return 0.0
    
    # 清理文本
    text1_clean = clean_text(text1)
    text2_clean = clean_text(text2)
    
    # 使用TF-IDF计算相似度
    vectorizer = TfidfVectorizer(stop_words='english', lowercase=True)
    
    try:
        tfidf_matrix = vectorizer.fit_transform([text1_clean, text2_clean])
        similarity_matrix = cosine_similarity(tfidf_matrix)
        return float(similarity_matrix[0, 1])
    except:
        # 如果向量化失败，使用简单的词汇重叠度
        words1 = set(text1_clean.lower().split())
        words2 = set(text2_clean.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union) if union else 0.0


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200, 
               preserve_sentences: bool = True) -> List[str]:
    """文本分块 - ✅ 已完成
    
    Args:
        text: 输入文本
        chunk_size: 块大小（字符数）
        overlap: 重叠大小（字符数）
        preserve_sentences: 是否保持句子完整性
        
    Returns:
        List[str]: 文本块列表
    """
    if not text:
        return []
    
    if len(text) <= chunk_size:
        return [text]
    
    chunks = []
    
    if preserve_sentences:
        # 基于句子的分块
        try:
            sentences = sent_tokenize(text)
        except:
            # 如果句子分割失败，使用简单的分割
            sentences = re.split(r'[.!?]+', text)
        
        current_chunk = ""
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # 检查添加当前句子是否超过块大小
            potential_chunk = current_chunk + " " + sentence if current_chunk else sentence
            
            if len(potential_chunk) <= chunk_size:
                current_chunk = potential_chunk
            else:
                # 如果当前块不为空，保存它
                if current_chunk:
                    chunks.append(current_chunk.strip())
                
                # 如果单个句子就超过块大小，按字符分割
                if len(sentence) > chunk_size:
                    # 递归分割长句子
                    sentence_chunks = chunk_text(sentence, chunk_size, overlap, False)
                    chunks.extend(sentence_chunks)
                    current_chunk = ""
                else:
                    current_chunk = sentence
        
        # 添加最后一块
        if current_chunk:
            chunks.append(current_chunk.strip())
    
    else:
        # 基于字符的分块
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunk = text[start:end]
            chunks.append(chunk)
            start = end - overlap if end < len(text) else end
    
    # 添加重叠处理
    if overlap > 0 and len(chunks) > 1:
        overlapped_chunks = []
        for i, chunk in enumerate(chunks):
            if i == 0:
                overlapped_chunks.append(chunk)
            else:
                # 添加与前一块的重叠部分
                prev_chunk = chunks[i-1]
                overlap_text = prev_chunk[-overlap:] if len(prev_chunk) > overlap else prev_chunk
                overlapped_chunk = overlap_text + " " + chunk
                overlapped_chunks.append(overlapped_chunk)
        
        chunks = overlapped_chunks
    
    return [chunk.strip() for chunk in chunks if chunk.strip()]


def calculate_text_hash(text: str) -> str:
    """计算文本哈希值 - ✅ 已完成
    
    Args:
        text: 输入文本
        
    Returns:
        str: SHA256哈希值
    """
    if not text:
        return ""
    
    # 标准化文本（移除多余空格、转换为小写）
    normalized_text = re.sub(r'\s+', ' ', text.strip().lower())
    
    # 计算SHA256哈希
    return hashlib.sha256(normalized_text.encode('utf-8')).hexdigest()


def detect_language(text: str) -> str:
    """检测文本语言 - ✅ 已完成
    
    Args:
        text: 输入文本
        
    Returns:
        str: 语言代码（如'en', 'zh', 'unknown'）
    """
    if not text:
        return "unknown"
    
    try:
        from langdetect import detect
        lang = detect(text)
        return lang
    except:
        # 如果langdetect不可用，使用简单的启发式方法
        # 检查中文字符
        chinese_char_count = len(re.findall(r'[\u4e00-\u9fff]', text))
        total_chars = len(re.findall(r'[\w\u4e00-\u9fff]', text))
        
        if total_chars == 0:
            return "unknown"
        
        chinese_ratio = chinese_char_count / total_chars
        
        if chinese_ratio > 0.1:
            return "zh"
        else:
            return "en"


def normalize_whitespace(text: str) -> str:
    """标准化空白字符 - ✅ 已完成
    
    Args:
        text: 输入文本
        
    Returns:
        str: 标准化后的文本
    """
    if not text:
        return ""
    
    # 将所有空白字符转换为标准空格
    text = re.sub(r'\s+', ' ', text)
    
    # 移除首尾空格
    text = text.strip()
    
    return text


def extract_sentences(text: str, max_sentences: int = 5) -> List[str]:
    """提取关键句子 - ✅ 已完成
    
    Args:
        text: 输入文本
        max_sentences: 最大句子数量
        
    Returns:
        List[str]: 关键句子列表
    """
    if not text:
        return []
    
    try:
        sentences = sent_tokenize(text)
    except:
        sentences = re.split(r'[.!?]+', text)
    
    # 过滤空句子
    sentences = [s.strip() for s in sentences if s.strip()]
    
    if len(sentences) <= max_sentences:
        return sentences
    
    # 使用简单的启发式方法选择重要句子
    # 1. 句子长度适中
    # 2. 包含更多关键词
    
    scored_sentences = []
    keywords = extract_keywords(text, max_keywords=20)
    keyword_set = set(keywords)
    
    for sentence in sentences:
        score = 0
        words = sentence.lower().split()
        
        # 基于关键词的评分
        keyword_count = sum(1 for word in words if word in keyword_set)
        score += keyword_count * 2
        
        # 基于句子长度的评分（偏好中等长度的句子）
        length_score = min(len(words) / 20, 1) * max(1 - len(words) / 50, 0)
        score += length_score
        
        scored_sentences.append((sentence, score))
    
    # 按评分排序并返回前N个
    scored_sentences.sort(key=lambda x: x[1], reverse=True)
    
    return [sentence for sentence, score in scored_sentences[:max_sentences]]
