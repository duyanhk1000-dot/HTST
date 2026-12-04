# -*- coding: utf-8 -*-
"""
Date utilities - Xử lý ngày tháng tiếng Việt
"""
from datetime import datetime, date
from typing import Union, Optional


def format_date_long(date_value: Union[str, datetime, date]) -> str:
    """
    Định dạng ngày dài tiếng Việt
    Ví dụ: "ngày 15 tháng 12 năm 2026"
    """
    months = ['', 'một', 'hai', 'ba', 'bốn', 'năm', 'sáu', 
              'bảy', 'tám', 'chín', 'mười', 'mười một', 'mười hai']
    
    parsed_date = _parse_date(date_value)
    
    return f"ngày {parsed_date.day} tháng {months[parsed_date.month]} năm {parsed_date.year}"


def format_date_short(date_value: Union[str, datetime, date]) -> str:
    """
    Định dạng ngày ngắn (DD/MM/YYYY)
    """
    parsed_date = _parse_date(date_value)
    return parsed_date.strftime("%d/%m/%Y")


def parse_date_short(date_str: str) -> Optional[date]:
    """
    Parse chuỗi ngày ngắn DD/MM/YYYY thành date object
    """
    try:
        parts = date_str.split('/')
        if len(parts) == 3:
            return date(int(parts[2]), int(parts[1]), int(parts[0]))
    except:
        pass
    return None


def _parse_date(date_value: Union[str, datetime, date]) -> date:
    """Parse various date formats to date object"""
    if isinstance(date_value, date):
        return date_value
    
    if isinstance(date_value, str):
        # Try ISO format first
        try:
            return datetime.fromisoformat(date_value).date()
        except:
            pass
        
        # Try DD/MM/YYYY
        return parse_date_short(date_value) or date.today()
    
    return date.today()
