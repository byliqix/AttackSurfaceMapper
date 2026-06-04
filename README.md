# AttackSurfaceMapper

## Overview

AttackSurfaceMapper is a high-performance reconnaissance and technology fingerprinting framework designed for:

- Bug Bounty Hunters
- Red Team Operators
- Penetration Testers
- Security Researchers
- Attack Surface Management (ASM)

The framework automatically identifies exposed technologies, web frameworks, CMS platforms, and infrastructure components from large target lists with optimized multi-threaded scanning.

---

## Features

### Web Framework Detection

| Technology | Status |
|------------|---------|
| Next.js | ✅ |
| React | ✅ |
| Laravel | ✅ |
| Livewire | ✅ |
| NodeJS / Express | ✅ |
| ColdFusion | ✅ |

### CMS Detection

| CMS | Status |
|------|---------|
| WordPress | ✅ |
| Joomla | ✅ |
| Drupal | ✅ |
| Moodle | ✅ |
| Prestashop | ✅ |

### Infrastructure Detection

| Service | Status |
|----------|---------|
| Apache Tomcat | ✅ |
| Jenkins | ✅ |
| CraftCMS | ✅ |
| ENV Exposure | ✅ |

---

## Performance Features

- Multi-threaded Architecture
- Retry Logic
- Passive-First Detection
- Full MD5 Deduplication
- Thread-Safe File Writing
- Session Reuse
- Memory Optimized
- Large Scale Target Processing

---

## Screenshot

```bash
[+] [NEXTJS, REACT] https://example.com
[+] [WORDPRESS] https://blog.example.com
[+] [NODEJS] https://api.example.com
[+] [ENV] https://dev.example.com/.env

[*] Scan Summary
[+] NEXTJS: 124
[+] REACT: 98
[+] WORDPRESS: 34
```

---

## Installation

```bash
git clone https://github.com/byliqix/AttackSurfaceMapper.git

cd AttackSurfaceMapper

pip install -r requirements.txt
```

---

## Usage

```bash
python asm.py
```

Input:

```text
Give me list: targets.txt

Choose CMS: 00

Give me threads: 100
```

---

## Detection Engine

The scanner combines:

- HTML Fingerprinting
- Header Analysis
- Cookie Analysis
- Framework Artifact Detection
- ColdFusion Hash Matching
- Environment Exposure Discovery

This approach minimizes false positives while maintaining high detection coverage.

---

## Benchmarks
