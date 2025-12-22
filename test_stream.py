#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""测试流式对话"""
import requests
import json
import time

print('测试流式对话...\n')
print('【问题】如何预防肾结石?\n')
print('【回复】', end='', flush=True)

start_time = time.time()
response = requests.post(
    'http://127.0.0.1:8000/api/v1/chat/stream',
    headers={'Content-Type': 'application/json'},
    json={'message': '如何预防肾结石?请给出3个简单建议。'},
    stream=True
)

full_content = ''
meta_info = None
event_type = None

for line in response.iter_lines():
    if not line:
        continue
    
    line = line.decode('utf-8')
    if line.startswith('event: '):
        event_type = line.split('event: ')[1]
    elif line.startswith('data: '):
        data = json.loads(line.split('data: ')[1])
        
        if event_type == 'delta':
            content = data.get('content', '')
            print(content, end='', flush=True)
            full_content += content
        elif event_type == 'meta':
            meta_info = data
        elif event_type == 'done':
            latency = data.get('latency_ms')
            print(f'\n\n【元信息】')
            print(f'模型: {meta_info.get("model")}')
            print(f'提供商: {meta_info.get("provider")}')
            print(f'延迟: {latency}ms')
            print(f'流式对话完成!')
