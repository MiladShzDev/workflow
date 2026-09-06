# MYAGENT — Project Architecture & Development State

## هدف پروژه

این پروژه یک Coding Agent شبیه Codex است که چند Provider هوش مصنوعی مبتنی بر WebView را در یک Agent Core مرکزی مدیریت می‌کند.

اصل معماری:

> Providerهای AI فقط نقش هوش، تحلیل، تولید کد و پیشنهاد را دارند. آنها نباید مستقیماً فایل یا Workspace کاربر را تغییر دهند.

تمام عملیات واقعی سیستم توسط Local Agent انجام می‌شود.

---

# معماری اصلی

```text
User
 ↓
Flutter Desktop UI
 ↓
WebView Providers
(ChatGPT / Claude / Gemini / Copilot / Perplexity)
 ↓
Flutter Bridge
 ↓
FastAPI Backend
 ↓
Agent Core
 ↓
Response Analyzer
 ↓
Action Extraction
 ↓
Action Validation
 ↓
Local Agent
 ↓
Workspace
```

---

# مسئولیت Providerها

Provider فقط خروجی تولید می‌کند:

- explanation
- code
- file suggestions
- commands
- architecture decisions
- debugging suggestions

Provider نباید:

- فایل ایجاد کند
- فایل ویرایش کند
- پوشه بسازد
- command اجرا کند

---

# مسیر واقعی اجرای Coding Task

```text
User Task
 ↓
Task Classification
 ↓
Provider Selection
 ↓
Send Prompt
 ↓
Receive Provider Response
 ↓
Response Analyzer
 ↓
Extract:
  - code blocks
  - file names
  - file paths
  - modifications
  - commands
 ↓
Generate ActionRequest
 ↓
Validate Action
 ↓
ActionExecutor
 ↓
Filesystem / Terminal / Git
```

---

# Local Agent

Local Agent مسئول اجرای واقعی است.

Components:

```text
ActionPlanner
ActionRegistry
ActionExecutor
FileSystemManager
Orchestrator
```

Actionهای اصلی:

```text
create_file
write_file
read_file
delete_file
move_file
create_directory
search_files
command
```

---

# اصلاح معماری Provider Pipeline

قبل از این اصلاح، Execution Engine اشتباهاً فرض می‌کرد Provider خروجی زیر را تولید می‌کند:

```json
{
 "actions": []
}
```

این مدل صحیح نیست.

مدل جدید:

```text
Provider Response
        ↓
ResponseParser
        ↓
ResponseAnalyzer
        ↓
ActionExtractor
        ↓
ActionValidator
        ↓
ActionExecutor
```

---

# مثال

ورودی کاربر:

```text
create card.py with a Card class
```

Provider ممکن است پاسخ دهد:

```python
class Card:
    pass
```

Analyzer باید خروجی را تبدیل کند به:

```json
{
 "name":"create_file",
 "parameters":{
   "path":"card.py",
   "content":"class Card:\n    pass"
 }
}
```

سپس Local Agent فایل را ایجاد می‌کند.

---

# Backend وضعیت فعلی

Backend با FastAPI اجرا می‌شود:

```text
http://127.0.0.1:8765
```

Components:

```text
Workspace Manager
FileSystemManager
Action Models
Action Registry
Action Executor
Orchestrator
Provider Manager
Provider Registry
AI Router
Provider Bridge
Execution Engine
Response Parser
Event Manager
Project Context
```

---

# Workspace

Workspace تنها محیطی است که Local Agent اجازه تغییر دارد.

Provider هیچ دسترسی مستقیم به آن ندارد.

---

# Provider Architecture

Providerهای فعلی:

```text
chatgpt_web
claude_web
gemini_web
copilot_web
perplexity_web
```

وظیفه:

```text
Login
Session
Send Prompt
Receive Response
```

---

# Flutter Desktop

Flutter مسئول:

```text
WebView
Provider Session
Bridge Communication
UI
```

Flutter نباید عملیات فایل سیستم انجام دهد.

---

# Current Development Priority

مرحله بعدی پروژه:

1. ساخت Response Analyzer
2. ساخت Code Extractor
3. ساخت File Change Detector
4. تبدیل خروجی Provider به ActionRequest
5. اتصال به ActionExecutor موجود
6. تست کامل:

```text
Prompt
 ↓
AI Provider
 ↓
Analyzer
 ↓
Action
 ↓
Filesystem
 ↓
Result
```
