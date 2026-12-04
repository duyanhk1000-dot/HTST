# -*- coding: utf-8 -*-
"""
Currency utilities - Chuyển đổi số tiền thành chữ tiếng Việt
"""
from typing import Union, Optional


def number_to_vi_text(number: Union[int, float, str]) -> str:
    """
    Chuyển số thành chữ tiếng Việt
    
    Args:
        number: Số cần chuyển
        
    Returns:
        Chuỗi chữ tiếng Việt
    """
    try:
        num = float(number) if isinstance(number, str) else number
    except (ValueError, TypeError):
        return "Không hợp lệ"
    
    if num < 0:
        return "âm " + number_to_vi_text(-num)
    
    if num == 0:
        return "không đồng"
    
    # Integer part
    int_part = int(num)
    result = _number_to_words(int_part) + " đồng"
    
    # Handle decimal parts if needed
    if num != int(num):
        # For now, we'll focus on integer amounts
        pass
    
    return result


def _number_to_words(n: int) -> str:
    """Chuyển số nguyên thành chữ"""
    if n == 0:
        return "không"
    
    units = ['', 'một', 'hai', 'ba', 'bốn', 'năm', 'sáu', 'bảy', 'tám', 'chín']
    teens = ['mười', 'mười một', 'mười hai', 'mười ba', 'mười bốn', 
             'mười lăm', 'mười sáu', 'mười bảy', 'mười tám', 'mười chín']
    tens = ['', '', 'hai mươi', 'ba mươi', 'bốn mươi', 'năm mươi', 
            'sáu mươi', 'bảy mươi', 'tám mươi', 'chín mươi']
    scales = ['', 'nghìn', 'triệu', 'tỷ']
    
    if n < 10:
        return units[n]
    elif n < 20:
        return teens[n - 10]
    elif n < 100:
        ten = n // 10
        unit = n % 10
        if unit == 0:
            return tens[ten]
        elif unit == 5:
            return tens[ten] + ' lăm'
        else:
            return tens[ten] + ' ' + units[unit]
    
    result = ""
    scale_idx = 0
    
    while n > 0:
        chunk = n % 1000
        if chunk != 0:
            chunk_str = _three_digit_to_words(chunk)
            if scale_idx > 0:
                chunk_str += " " + scales[scale_idx]
            result = chunk_str + (", " + result if result else "")
        n //= 1000
        scale_idx += 1
    
    return result.strip()


def _three_digit_to_words(n: int) -> str:
    """Chuyển 3 chữ số thành chữ"""
    if n == 0:
        return ""
    
    hundreds = ['', 'một', 'hai', 'ba', 'bốn', 'năm', 'sáu', 'bảy', 'tám', 'chín']
    units = ['', 'một', 'hai', 'ba', 'bốn', 'năm', 'sáu', 'bảy', 'tám', 'chín']
    tens = ['', '', 'hai mươi', 'ba mươi', 'bốn mươi', 'năm mươi', 
            'sáu mươi', 'bảy mươi', 'tám mươi', 'chín mươi']
    
    result = ""
    
    h = n // 100
    t = (n % 100) // 10
    u = n % 10
    
    if h > 0:
        result += hundreds[h] + " trăm"
    
    if t > 0:
        if result:
            result += ", "
        if t == 1 and u > 5:
            result += "mười năm"
        elif t == 1 and u <= 5:
            result += _number_to_words(10 + u)
        elif u == 5:
            result += tens[t] + " lăm"
        else:
            result += tens[t] + " " + units[u]
    elif h > 0 and u > 0:
        result += " lẻ " + units[u]
    elif t == 0 and h > 0 and u > 0:
        result += " lẻ " + units[u]
    
    return result


if __name__ == "__main__":
    # Test cases
    test_numbers = [0, 1, 10, 15, 20, 25, 99, 100, 123, 1000, 10000, 100000, 1000000]
    
    for num in test_numbers:
        print(f"{num:>10} -> {number_to_vi_text(num)}")
