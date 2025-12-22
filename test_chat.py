#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""测试非流式对话"""
import requests
import json

print('测试非流式对话...\n')

response = requests.post(
    'http://127.0.0.1:8000/api/v1/chat',
    headers={'Content-Type': 'application/json'},
    json={'message': '你好,请简单介绍一下你自己'}
)

print(f'状态码: {response.status_code}\n')

if response.status_code == 200:
    data = response.json()
    print('✅ 对话成功!\n')
    print(f'【回复】\n{data["reply"]}\n')
    if 'meta' in data:
        meta = data['meta']
        print(f'【元信息】')
        print(f'模型: {meta.get("model")}')
        print(f'提供商: {meta.get("provider")}')
        print(f'延迟: {meta.get("latency_ms")}ms')
else:
    print(f'❌ 请求失败')
    print(response.text)
