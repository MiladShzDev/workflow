# Provider Contract

## Provider Responsibility
Reasoning، planning، coding، research، analysis و response generation.

## Provider Non-Responsibilities
Filesystem mutation، command execution و اجرای Action خارج از Local Agent.

## Result Requirements
Provider result باید قابل parse و canonicalize باشد و failure/metadata/semantic intent را بدون اعتماد ضمنی منتقل کند.

## Routing
Provider selection باید policy-driven باشد و fan-out ناخواسته ایجاد نکند.
