MinerU 提供两种文档解析 API，满足不同场景需求：

* 🎯 **精准解析 API** — 需填写token（API管理页面自定创建），支持单文件/批量、表格/公式/多格式输出
* ⚡ **Agent 轻量解析 API** — 免登录，IP 限频防滥用，专为 AI Agent 工作流设计

* * *

## 模式对比

* * *

## 🎯 精准解析 API

> 需填写token（API管理页面自定创建），支持 pipeline / vlm / MinerU-HTML 三种模型，单文件和批量均支持。

## 概述

MinerU 的精准解析 API 专为需要高精度、深层次结构化提取的复杂文档设计。它能够智能识别并处理各类复杂版式、多模态内容（如表格、数学公式、图表、图片、多栏布局等），将文档内容转化为高质量的结构化数据。

**核心特性：**

* **极致精度**：提供行业领先的解析准确性，尤其擅长处理非标准和复杂文档
* **深度结构化**：不仅仅是文本提取，更能深度理解文档的版面和语义，输出包含丰富层级关系的结构化数据
* **多模态支持**：全面支持文本、表格、图片、公式等多种内容类型的精准识别与提取
* **复杂版式适应**：有效应对扫描件、排版混乱、水印干扰等复杂文档场景

**文件限制：**

* * *

## 1.单个文件解析

### 创建解析任务

**接口说明**

适用于通过 API 创建解析任务的场景，用户需在 Header 中填写 Token（可在 API 管理页面自定创建）。 注意：

* 单个文件大小不能超过 200MB,文件页数不超出 200 页
* 每个账号每天享有 1000 页最高优先级解析额度，超过 1000 页的部分优先级降低
* 因网络限制，github、aws 等国外 URL 会请求超时
* 该接口不支持文件直接上传
* header头中需要包含 Authorization 字段，格式为 Bearer + 空格 + Token

**Python 请求示例（适用于pdf、doc、ppt、excel、图片文件）：**

`import requests token = "API管理页面自定创建的token" url = "https://mineru.net/api/v4/extract/task" header = {     "Content-Type": "application/json",     "Authorization": f"Bearer {token}" } data = {     "url": "https://cdn-mineru.openxlab.org.cn/demo/example.pdf",     "model_version": "vlm" } res = requests.post(url,headers=header,json=data) print(res.status_code) print(res.json()) print(res.json()["data"])`

**Python 请求示例（适用于html文件）：**

`import requests token = "API管理页面自定创建的token" url = "https://mineru.net/api/v4/extract/task" header = {     "Content-Type": "application/json",     "Authorization": f"Bearer {token}" } data = {     "url": "https://****",     "model_version": "MinerU-HTML" } res = requests.post(url,headers=header,json=data) print(res.status_code) print(res.json()) print(res.json()["data"])`

**CURL 请求示例（适用于pdf、doc、ppt、excel、图片文件）：**

`curl --location --request POST 'https://mineru.net/api/v4/extract/task' \ --header 'Authorization: Bearer ***' \ --header 'Content-Type: application/json' \ --header 'Accept: */*' \ --data-raw '{     "url": "https://cdn-mineru.openxlab.org.cn/demo/example.pdf",     "model_version": "vlm" }'`

**CURL 请求示例（适用于html文件）：**

`curl --location --request POST 'https://mineru.net/api/v4/extract/task' \ --header 'Authorization: Bearer ***' \ --header 'Content-Type: application/json' \ --header 'Accept: */*' \ --data-raw '{     "url": "https://****",     "model_version": "MinerU-HTML" }'`

**请求体参数说明**

**响应参数说明**

**响应示例**

`{   "code": 0,   "data": {     "task_id": "a90e6ab6-44f3-4554-b4***"   },   "msg": "ok",   "trace_id": "c876cd60b202f2396de1f9e39a1b0172" }`

### 获取任务结果

**接口说明**

通过 task_id 查询提取任务目前的进度，任务处理完成后，接口会响应对应的提取详情。

**Python 请求示例**

`import requests token = "API管理页面自定创建的token" task_id = "上一步创建任务返回的 task_id" url = f"https://mineru.net/api/v4/extract/task/{task_id}" header = {     "Content-Type": "application/json",     "Authorization": f"Bearer {token}" } res = requests.get(url, headers=header) print(res.status_code) print(res.json()) print(res.json()["data"])`

**CURL 请求示例**

`curl --location --request GET 'https://mineru.net/api/v4/extract/task/{task_id}' \ --header 'Authorization: Bearer *****' \ --header 'Accept: */*'`

**响应参数说明**

**响应示例**

`{   "code": 0,   "data": {     "task_id": "47726b6e-46ca-4bb9-******",     "state": "running",     "err_msg": "",     "extract_progress": {       "extracted_pages": 1,       "total_pages": 2,       "start_time": "2025-01-20 11:43:20"     }   },   "msg": "ok",   "trace_id": "c876cd60b202f2396de1f9e39a1b0172" }`

`{   "code": 0,   "data": {     "task_id": "47726b6e-46ca-4bb9-******",     "state": "done",     "full_zip_url": "https://cdn-mineru.openxlab.org.cn/pdf/018e53ad-d4f1-475d-b380-36bf24db9914.zip",     "err_msg": ""   },   "msg": "ok",   "trace_id": "c876cd60b202f2396de1f9e39a1b0172" }`

## 2.批量文件解析

### 本地文件批量上传解析

**接口说明**

适用于本地文件上传解析的场景，可通过此接口批量申请文件上传链接，上传文件后，系统会自动提交解析任务 注意：

* 申请的文件上传链接有效期为 24 小时，请在有效期内完成文件上传
* 上传文件时，无须设置 Content-Type 请求头
* 文件上传完成后，无须调用提交解析任务接口。系统会自动扫描已上传完成文件自动提交解析任务
* 单次申请链接不能超过 50 个
* header头中需要包含 Authorization 字段，格式为 Bearer + 空格 + Token

**Python 请求示例（适用于pdf、doc、ppt、excel、图片文件）：**

`import requests token = "API管理页面自定创建的token" url = "https://mineru.net/api/v4/file-urls/batch" header = {     "Content-Type": "application/json",     "Authorization": f"Bearer {token}" } data = {     "files": [         {"name":"demo.pdf", "data_id": "abcd"}     ],     "model_version":"vlm" } file_path = ["demo.pdf"] try:     response = requests.post(url,headers=header,json=data)     if response.status_code == 200:         result = response.json()         print('response success. result:{}'.format(result))         if result["code"] == 0:             batch_id = result["data"]["batch_id"]             urls = result["data"]["file_urls"]             print('batch_id:{},urls:{}'.format(batch_id, urls))             for i in range(0, len(urls)):                 with open(file_path[i], 'rb') as f:                     res_upload = requests.put(urls[i], data=f)                     if res_upload.status_code == 200:                         print(f"{urls[i]} upload success")                     else:                         print(f"{urls[i]} upload failed")         else:             print('apply upload url failed,reason:{}'.format(result["msg"]))     else:         print('response not success. status:{} ,result:{}'.format(response.status_code, response)) except Exception as err:     print(err)`

**Python 请求示例（适用于html文件）：**

`import requests token = "API管理页面自定创建的token" url = "https://mineru.net/api/v4/file-urls/batch" header = {     "Content-Type": "application/json",     "Authorization": f"Bearer {token}" } data = {     "files": [         {"name":"demo.html", "data_id": "abcd"}     ],     "model_version":"MinerU-HTML" } file_path = ["demo.html"] try:     response = requests.post(url,headers=header,json=data)     if response.status_code == 200:         result = response.json()         print('response success. result:{}'.format(result))         if result["code"] == 0:             batch_id = result["data"]["batch_id"]             urls = result["data"]["file_urls"]             print('batch_id:{},urls:{}'.format(batch_id, urls))             for i in range(0, len(urls)):                 with open(file_path[i], 'rb') as f:                     res_upload = requests.put(urls[i], data=f)                     if res_upload.status_code == 200:                         print(f"{urls[i]} upload success")                     else:                         print(f"{urls[i]} upload failed")         else:             print('apply upload url failed,reason:{}'.format(result["msg"]))     else:         print('response not success. status:{} ,result:{}'.format(response.status_code, response)) except Exception as err:     print(err)`

**CURL 请求示例（适用于pdf、doc、ppt、excel、图片文件）：**

`curl --location --request POST 'https://mineru.net/api/v4/file-urls/batch' \ --header 'Authorization: Bearer ***' \ --header 'Content-Type: application/json' \ --header 'Accept: */*' \ --data-raw '{     "files": [         {"name":"demo.pdf", "data_id": "abcd"}     ],     "model_version": "vlm" }'`

**CURL 请求示例（适用于html文件）：**

`curl --location --request POST 'https://mineru.net/api/v4/file-urls/batch' \ --header 'Authorization: Bearer ***' \ --header 'Content-Type: application/json' \ --header 'Accept: */*' \ --data-raw '{     "files": [         {"name":"demo.html", "data_id": "abcd"}     ],     "model_version": "MinerU-HTML" }'`

**CURL 文件上传示例：**

`curl -X PUT -T /path/to/your/file.pdf 'https://****'`

**请求体参数说明**

**响应参数说明**

**响应示例**

`{   "code": 0,   "data": {     "batch_id": "2bb2f0ec-a336-4a0a-b61a-241afaf9cc87",     "file_urls": ["https://***"]   },   "msg": "ok",   "trace_id": "c876cd60b202f2396de1f9e39a1b0172" }`

### url 批量上传解析

**接口说明**

适用于通过 API 批量创建提取任务的场景 注意：

* 单次申请链接不能超过 50 个
* 文件大小不能超过 200MB,文件页数不超出 200 页
* 因网络限制，github、aws 等国外 URL 会请求超时
* header头中需要包含 Authorization 字段，格式为 Bearer + 空格 + Token

**Python 请求示例（适用于pdf、doc、ppt、excel、图片文件）：**

`import requests token = "API管理页面自定创建的token" url = "https://mineru.net/api/v4/extract/task/batch" header = {     "Content-Type": "application/json",     "Authorization": f"Bearer {token}" } data = {     "files": [         {"url":"https://cdn-mineru.openxlab.org.cn/demo/example.pdf", "data_id": "abcd"}     ],     "model_version": "vlm" } try:     response = requests.post(url,headers=header,json=data)     if response.status_code == 200:         result = response.json()         print('response success. result:{}'.format(result))         if result["code"] == 0:             batch_id = result["data"]["batch_id"]             print('batch_id:{}'.format(batch_id))         else:             print('submit task failed,reason:{}'.format(result["msg"]))     else:         print('response not success. status:{} ,result:{}'.format(response.status_code, response)) except Exception as err:     print(err)`

**Python 请求示例（适用于html文件）：**

`import requests token = "API管理页面自定创建的token" url = "https://mineru.net/api/v4/extract/task/batch" header = {     "Content-Type": "application/json",     "Authorization": f"Bearer {token}" } data = {     "files": [         {"url":"https://***", "data_id": "abcd"}     ],     "model_version": "MinerU-HTML" } try:     response = requests.post(url,headers=header,json=data)     if response.status_code == 200:         result = response.json()         print('response success. result:{}'.format(result))         if result["code"] == 0:             batch_id = result["data"]["batch_id"]             print('batch_id:{}'.format(batch_id))         else:             print('submit task failed,reason:{}'.format(result["msg"]))     else:         print('response not success. status:{} ,result:{}'.format(response.status_code, response)) except Exception as err:     print(err)`

**CURL 请求示例（适用于pdf、doc、ppt、excel、图片文件）：**

`curl --location --request POST 'https://mineru.net/api/v4/extract/task/batch' \ --header 'Authorization: Bearer ***' \ --header 'Content-Type: application/json' \ --header 'Accept: */*' \ --data-raw '{     "files": [         {"url":"https://cdn-mineru.openxlab.org.cn/demo/example.pdf", "data_id": "abcd"}     ],     "model_version": "vlm" }'`

**CURL 请求示例（适用于html文件）：**

`curl --location --request POST 'https://mineru.net/api/v4/extract/task/batch' \ --header 'Authorization: Bearer ***' \ --header 'Content-Type: application/json' \ --header 'Accept: */*' \ --data-raw '{     "files": [         {"url":"https://***", "data_id": "abcd"}     ],     "model_version": "MinerU-HTML" }'`

**请求体参数说明**

**请求体示例**

`{   "files": [     {       "url": "https://cdn-mineru.openxlab.org.cn/demo/example.pdf",       "data_id": "abcd"     }   ],   "model_version": "vlm" }`

**响应参数说明**

**响应示例**

`{   "code": 0,   "data": {     "batch_id": "2bb2f0ec-a336-4a0a-b61a-241afaf9cc87"   },   "msg": "ok",   "trace_id": "c876cd60b202f2396de1f9e39a1b0172" }`

### 批量获取任务结果

**接口说明**

通过 batch_id 批量查询提取任务的进度。

**Python 请求示例**

`import requests token = "API管理页面自定创建的token" batch_id = "上一步批量提交返回的 batch_id" url = f"https://mineru.net/api/v4/extract-results/batch/{batch_id}" header = {     "Content-Type": "application/json",     "Authorization": f"Bearer {token}" } res = requests.get(url, headers=header) print(res.status_code) print(res.json()) print(res.json()["data"])`

**CURL 请求示例**

`curl --location --request GET 'https://mineru.net/api/v4/extract-results/batch/{batch_id}' \ --header 'Authorization: Bearer *****' \ --header 'Accept: */*'`

**响应参数说明**

**响应示例**

`{   "code": 0,   "data": {     "batch_id": "2bb2f0ec-a336-4a0a-b61a-241afaf9cc87",     "extract_result": [       {         "file_name": "example.pdf",         "state": "done",         "err_msg": "",         "full_zip_url": "https://cdn-mineru.openxlab.org.cn/pdf/018e53ad-d4f1-475d-b380-36bf24db9914.zip"       },       {         "file_name": "demo.pdf",         "state": "running",         "err_msg": "",         "extract_progress": {           "extracted_pages": 1,           "total_pages": 2,           "start_time": "2025-01-20 11:43:20"         }       }     ]   },   "msg": "ok",   "trace_id": "c876cd60b202f2396de1f9e39a1b0172" }`

### 常见错误码

* * *

## ⚡ Agent 轻量解析 API

> 免登录，无需 Token，IP 限频防滥用。专为 OpenClaw 等 AI Agent 场景设计，仅输出 Markdown，免登录零门槛。

## 概述

Agent 轻量解析接口专为 OpenClaw 等 AI Agent 场景设计，提供快速、免登录的文档解析能力。

**核心特性：**

* **无需登录**：通过 IP 限频防滥用，无需 Token
* **轻量快速**：PDF、图片使用 pipeline 轻量模型，禁用表格/公式识别，追求最快解析速度; Word、PPT使用Office原生API解析
* **统一输出**：仅输出 Markdown 格式，返回 CDN 链接
* **双模式提交**：URL 解析和文件上传为独立接口，文件上传采用签名上传模式

**文件限制：**

**IP 限频：**

* 每 IP 每分钟提交请求数有限制
* 超出限制将返回 HTTP 429 状态码

* * *

## 1. URL 解析接口

**接口说明**

提交一个远程文件 URL 进行解析。后端自动下载并解析文件。

接口为异步返回模式，提交成功后返回 `task_id`，需通过查询接口轮询结果。

**请求地址**

```
POST https://mineru.net/api/v1/agent/parse/url
```

**请求体参数说明（JSON）**

**注意：**

* 无需 Authorization 请求头
* 请求体为 JSON 格式（`Content-Type: application/json`），不支持 multipart/form-data

**Python 请求示例**

`import requests url = "https://mineru.net/api/v1/agent/parse/url" data = {     "url": "https://cdn-mineru.openxlab.org.cn/demo/example.pdf",     "language": "ch",     "page_range": "1-10",     "enable_table": True,     "is_ocr": False,     "enable_formula": True } res = requests.post(url, json=data) print(res.json())`

**CURL 请求示例**

`curl --location --request POST 'https://mineru.net/api/v1/agent/parse/url' \ --header 'Content-Type: application/json' \ --data-raw '{     "url": "https://cdn-mineru.openxlab.org.cn/demo/example.pdf",     "language": "ch",     "page_range": "1-10",     "enable_table": true,     "is_ocr": false,     "enable_formula": true }'`

**响应参数说明**

**响应示例**

`{   "code": 0,   "data": {     "task_id": "a90e6ab6-44f3-4554-b459-b62fe4c6b43605"   },   "msg": "ok",   "trace_id": "c876cd60b202f2396de1f9e39a1b0172" }`

* * *

## 2. 本地文件上传接口（签名上传）

**接口说明**

提交一个文件上传解析任务。接口采用**签名上传模式**：

1. 调用本接口，传入文件名等参数，获取 `task_id`、OSS 签名上传 URL（`file_url`）
2. 客户端使用 `PUT` 方法将文件直接上传到 `file_url`
3. 上传完成后，后端自动检测并开始解析
4. 通过查询接口轮询解析结果

**请求地址**

```
POST https://mineru.net/api/v1/agent/parse/file
```

**请求体参数说明（JSON）**

**注意：**

* 无需 Authorization 请求头
* 请求体为 JSON 格式（`application/json`）
* 不支持批量上传，每次请求只能上传一个文件

**响应参数说明**

**响应示例**

`{   "code": 0,   "data": {     "task_id": "a90e6ab6-44f3-4554-b459-b62fe4c6b43605",     "file_url": "https://oss-mineru.openxlab.org.cn/agent/a90e6ab6-...pdf?Expires=..."   },   "msg": "ok",   "trace_id": "c876cd60b202f2396de1f9e39a1b0172" }`

**Python 请求示例（完整签名上传流程）**

`import requests # 第一步：获取签名上传 URL api_url = "https://mineru.net/api/v1/agent/parse/file" data = {     "file_name": "document.pdf",     "language": "ch",     "page_range": "1-10",     "enable_table": True,     "is_ocr": False,     "enable_formula": True } res = requests.post(api_url, json=data) result = res.json() task_id = result["data"]["task_id"] file_url = result["data"]["file_url"] print(f"任务已创建, task_id: {task_id}") # 第二步：PUT 上传文件到 OSS with open("document.pdf", "rb") as f:     put_res = requests.put(file_url, data=f)     print(f"文件上传状态: {put_res.status_code}")`

**CURL 请求示例**

`# 第一步：获取签名上传 URL curl --location --request POST 'https://mineru.net/api/v1/agent/parse/file' \ --header 'Content-Type: application/json' \ --data-raw '{     "file_name": "document.pdf",     "language": "ch",     "page_range": "1-10",     "enable_table": true,     "is_ocr": false,     "enable_formula": true }'  # 第二步：PUT 上传文件到返回的 file_url curl --location --request PUT '<file_url>' \ --data-binary '@document.pdf'`

* * *

## 3. 查询解析结果

**接口说明**

通过 `task_id` 查询解析任务的状态和结果。任务处理完成后，响应中包含 Markdown 结果文件的 CDN 下载链接。

**请求地址**

```
GET https://mineru.net/api/v1/agent/parse/{task_id}
```

**Python 请求示例**

`import requests task_id = "a90e6ab6-44f3-4554-b459-b62fe4c6b43605" url = f"https://mineru.net/api/v1/agent/parse/{task_id}" res = requests.get(url) print(res.json())`

**CURL 请求示例**

`curl --location --request GET 'https://mineru.net/api/v1/agent/parse/{task_id}'`

**响应参数说明**

**响应示例（等待文件上传 — 仅文件上传模式）**

`{   "code": 0,   "data": {     "task_id": "a90e6ab6-44f3-4554-b459-b62fe4c6b43605",     "state": "waiting-file"   },   "msg": "ok",   "trace_id": "c876cd60b202f2396de1f9e39a1b0172" }`

**响应示例（处理中）**

`{   "code": 0,   "data": {     "task_id": "a90e6ab6-44f3-4554-b459-b62fe4c6b43605",     "state": "running"   },   "msg": "ok",   "trace_id": "c876cd60b202f2396de1f9e39a1b0172" }`

**响应示例（完成）**

`{   "code": 0,   "data": {     "task_id": "a90e6ab6-44f3-4554-b459-b62fe4c6b43605",     "state": "done",     "markdown_url": "https://cdn-mineru.openxlab.org.cn/pdf/a90e6ab6-.../full.md"   },   "msg": "ok",   "trace_id": "c876cd60b202f2396de1f9e39a1b0172" }`

**响应示例（失败）**

`{   "code": 0,   "data": {     "task_id": "a90e6ab6-44f3-4554-b459-b62fe4c6b43605",     "state": "failed",     "err_code": -30003,     "err_msg": "file page count exceeds lightweight API limit (50 pages), please use the standard API"   },   "msg": "ok",   "trace_id": "c876cd60b202f2396de1f9e39a1b0172" }`

* * *

## 完整使用示例（Python）

**URL 模式**

`def parse_by_url(url, language="ch", page_range=None, enable_table=True, is_ocr=False, enable_formula=True):     """通过 URL 提交文档解析任务并等待结果。"""     # 1. 提交 URL 解析任务     data = {"url": url, "language": language, "enable_table": enable_table, "is_ocr": is_ocr, "enable_formula": enable_formula}     if page_range:         data["page_range"] = page_range     resp = requests.post(f"{BASE_URL}/parse/url", json=data)     result = resp.json()     if result["code"] != 0:         print(f"提交失败: {result['msg']}")         return None     task_id = result["data"]["task_id"]     print(f"任务已提交, task_id: {task_id}")     # 2. 轮询等待结果     return poll_result(task_id)  def poll_result(task_id, timeout=300, interval=3):     """轮询查询解析结果。"""     state_labels = {         "uploading": "文件下载中",         "pending": "排队中",         "running": "解析中",         "waiting-file": "等待文件上传",     }     start = time.time()     while time.time() - start < timeout:         resp = requests.get(f"{BASE_URL}/parse/{task_id}")         result = resp.json()         state = result["data"]["state"]         elapsed = int(time.time() - start)         if state == "done":             markdown_url = result["data"]["markdown_url"]             print(f"[{elapsed}s] 解析完成, Markdown 下载链接: {markdown_url}")             md_resp = requests.get(markdown_url)             return md_resp.text         if state == "failed":             print(f"[{elapsed}s] 解析失败: {result['data'].get('err_msg', '未知错误')}")             return None         print(f"[{elapsed}s] {state_labels.get(state, state)}...")         time.sleep(interval)     print(f"轮询超时 ({timeout}s)，请稍后手动查询 task_id: {task_id}")     return None  # 使用示例 content = parse_by_url("https://cdn-mineru.openxlab.org.cn/demo/example.pdf")`

**文件上传模式（签名上传）**

`import requests import time BASE_URL = "https://mineru.net/api/v1/agent" def parse_by_file(file_path, language="ch", page_range=None, enable_table=True, is_ocr=False, enable_formula=True):     """通过文件上传提交文档解析任务并等待结果。"""     file_name = file_path.split("/")[-1].split("\\")[-1]     # 1. 获取签名上传 URL     data = {"file_name": file_name, "language": language, "enable_table": enable_table, "is_ocr": is_ocr, "enable_formula": enable_formula}     if page_range:         data["page_range"] = page_range     resp = requests.post(f"{BASE_URL}/parse/file", json=data)     result = resp.json()     if result["code"] != 0:         print(f"获取上传链接失败: {result['msg']}")         return None     task_id = result["data"]["task_id"]     file_url = result["data"]["file_url"]     print(f"任务已创建, task_id: {task_id}")     # 2. PUT 上传文件到 OSS     with open(file_path, "rb") as f:         put_resp = requests.put(file_url, data=f)         if put_resp.status_code not in (200, 201):             print(f"文件上传失败, HTTP {put_resp.status_code}")             return None     print("文件上传成功，等待解析...")     # 3. 轮询等待结果     return poll_result(task_id)  def poll_result(task_id, timeout=300, interval=3):     """轮询查询解析结果。"""     state_labels = {         "pending": "排队中",         "running": "解析中",         "waiting-file": "等待文件上传",     }     start = time.time()     while time.time() - start < timeout:         resp = requests.get(f"{BASE_URL}/parse/{task_id}")         result = resp.json()         state = result["data"]["state"]         elapsed = int(time.time() - start)         if state == "done":             markdown_url = result["data"]["markdown_url"]             print(f"[{elapsed}s] 解析完成, Markdown 下载链接: {markdown_url}")             md_resp = requests.get(markdown_url)             return md_resp.text         if state == "failed":             print(f"[{elapsed}s] 解析失败: {result['data'].get('err_msg', '未知错误')}")             return None         print(f"[{elapsed}s] {state_labels.get(state, state)}...")         time.sleep(interval)     print(f"轮询超时 ({timeout}s)，请稍后手动查询 task_id: {task_id}")     return None  # 使用示例 content = parse_by_file("./document.pdf")`

* * *

## Agent 专属错误码

* * *

## language 取值参考

`language` 字段建议按下表传入。默认值为 `ch`。

#### Standalone language packs

#### Language family packs