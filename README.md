# ASD-STE100-Ko

ASD-STE100-Ko는 LLM이 한국어 답변과 문서를 짧고 정확하게 쓰게 하는 에이전트 스킬입니다. 규칙의 뿌리는 ASD-STE100입니다. ASD-STE100은 항공 정비 매뉴얼에 쓰는 통제 영어입니다. 이 스킬은 그 원칙을 한국어 문법에 맞게 다시 썼습니다.

채팅 답변과 작업 보고에는 개조식을 더했습니다. 개조식은 결론을 먼저 쓰고 항목을 명사형으로 끝내는 형식입니다. AI slop 어휘는 AI 글에 흔한 빈말입니다. 스킬은 번역투와 AI slop 어휘를 목록으로 정해 지웁니다.

말투만 바꾸는 스타일 지시와 달리 규칙마다 번호가 있습니다. 린터는 규칙 위반을 셉니다. Claude Code와 Codex에는 이 스킬을 플러그인으로 설치할 수 있습니다. 설치하지 않고 에이전트에게 규칙 파일만 읽게 할 수 있습니다.

## 설치 없이 사용하기

에이전트에게 이 레포 주소를 주면 설치 없이 규칙을 쓸 수 있습니다. 이 절은 그때 에이전트가 읽을 지시입니다.

사용자가 설치 없이 이 레포의 규칙으로 글을 쓰라고 하면 이 절을 따르세요. 규칙 원문은 아래 주소에 있습니다:

```text
https://raw.githubusercontent.com/MOON-HJ/ASD-STE100-Ko/main/skills/asd-ste100-ko/SKILL.md
```

GitHub의 `blob` 주소를 쓰지 마세요. `blob` 주소는 원문 대신 HTML 페이지를 줍니다.

1. 위 주소에서 `SKILL.md`를 끝까지 읽으세요.
2. 도구가 원문 대신 요약을 주면 `curl`로 원문을 받으세요.
3. `SKILL.md`의 `references/` 경로는 `SKILL.md`가 있는 디렉터리를 기준으로 읽으세요.

훅은 정해진 때에 에이전트가 자동으로 실행하는 스크립트입니다. 설치하지 않으면 훅이 동작하지 않습니다. 그래서 다음 일을 직접 하세요:

- 대화를 요약해 줄인 뒤에는 `SKILL.md`를 다시 읽으세요.
- 글을 내기 전에 `SKILL.md`의 "내기 전 자가 점검"을 하세요.
- 셸과 Python 3.9 이상이 있으면 린터로 확인하세요. 린터 사용법은 아래 "린터" 절에 있습니다.

## 설치

### Claude Code

다음 명령은 `claude` CLI가 있는 셸에서 실행하세요.

1. 마켓플레이스를 더하세요:

   ```bash
   claude plugin marketplace add MOON-HJ/ASD-STE100-Ko
   ```

2. 플러그인을 설치하세요:

   ```bash
   claude plugin install asd-ste100-ko@asd-ste100-ko
   ```

3. 새 세션을 여세요. 스킬과 훅은 새 세션부터 동작합니다.

로컬 체크아웃에서 설치하려면 1단계 대신 다음 두 단계를 하세요:

1. 레포를 clone하세요:

   ```bash
   git clone https://github.com/MOON-HJ/ASD-STE100-Ko.git
   ```

2. clone한 경로로 마켓플레이스를 더하세요. `<레포를 clone한 경로>`를 실제 경로로 바꾸세요:

   ```bash
   claude plugin marketplace add <레포를 clone한 경로>
   ```

그다음 위의 2단계와 3단계를 그대로 하세요.

출력 스타일을 쓰려면 `/config`의 Output style에서 `asd-ste100-ko`를 고르세요.

플러그인을 지우려면 다음 순서로 실행하세요:

1. 플러그인을 지우세요:

   ```bash
   claude plugin uninstall asd-ste100-ko@asd-ste100-ko
   ```

2. 마켓플레이스를 지우세요:

   ```bash
   claude plugin marketplace remove asd-ste100-ko
   ```

### Codex

Codex는 `.codex-plugin/plugin.json`과 `.agents/plugins/marketplace.json`을 읽습니다. Codex용 SessionStart 훅은 `.codex-plugin/hooks.json`에 있습니다.

아래 두 명령은 아직 실행하지 않았습니다. 그래서 동작은 확인 필요입니다. 다음 명령은 `codex` CLI가 있는 셸에서 실행하세요.

1. 마켓플레이스를 더하세요:

   ```bash
   codex plugin marketplace add MOON-HJ/ASD-STE100-Ko
   ```

2. 플러그인을 더하세요:

   ```bash
   codex plugin add asd-ste100-ko@asd-ste100-ko
   ```

Codex는 훅을 처음 실행하기 전에 그 훅을 믿을지 묻습니다. 훅을 승인하려면 Codex에서 `/hooks`를 여세요.

Codex에서는 SessionStart 훅만 동작합니다. 파일 점검 훅과 답변 점검 훅은 Claude Code에서만 동작합니다.

## 구성 요소

| # | 구성 요소 | 하는 일 | 적용 | 필요한 것 |
|---|---|---|---|---|
| 1 | 스킬 | 전체 규칙과 참고 파일을 담습니다. 모델이 필요할 때 읽습니다. | 자동 | 없음 |
| 2 | SessionStart 훅 | 세션마다 축약 규칙과 `SKILL.md`의 절대 경로를 넣습니다. | 자동 | Node.js |
| 3 | 파일 점검 훅 | 모델이 쓰거나 고친 `.md` 파일을 린터로 확인합니다. 위반은 모델에 알립니다. | 자동 | Python 3.9 이상 |
| 4 | 답변 점검 훅 | 모델의 마지막 답변을 확인합니다. 위반은 화면에 알립니다. | 자동 | Python 3.9 이상 |
| 5 | 출력 스타일 | SessionStart 훅과 같은 축약 규칙을 시스템 프롬프트에 넣습니다. | 선택 | 없음 |
| 6 | 린터 CLI | 파일이나 답변의 규칙 위반을 JSON으로 셉니다. | 수동 | Python 3.9 이상 |

두 점검 훅은 작업을 막지 않습니다. 파일 점검 훅은 한글 비율이 30% 미만인 파일과 `.claude/` 경로의 파일을 건너뜁니다. 린터는 코드 블록과 인라인 코드 안을 세지 않습니다.

## 규칙 요약

전체 규칙은 [`skills/asd-ste100-ko/SKILL.md`](skills/asd-ste100-ko/SKILL.md)에 있습니다. 번호표는 [`references/rule-catalog.md`](skills/asd-ste100-ko/references/rule-catalog.md)에 있습니다.

### 공통 원칙

| # | 번호 | 규칙 |
|---|---|---|
| 1 | C1 | 한 문장에 생각 하나. 절차문 15어절, 설명문 20어절, 문단 6문장 이하 |
| 2 | C2 | 한 단어에 한 뜻, 한 뜻에 한 단어 |
| 3 | C3 | 능동태, 행위자를 주어로. 이중 피동과 "~에 의해" 금지 |
| 4 | C4 | 단순 현재와 단순 과거. 진행이 아니면 "-고 있다" 금지 |
| 5 | C5 | 조건은 "-면"으로 명령 앞에. "만약"과 명령 뒤 "단, ~경우" 금지 |
| 6 | C6 | 명사는 3개까지만 잇기 |
| 7 | C7 | 경고는 할 일 먼저, 이유 다음 |
| 8 | C8 | 코드, 식별자, 명령, 경로, 제품 이름, 수치는 원문 그대로 |
| 9 | C9 | 세미콜론, em-dash, 괄호 속 설명 남발 금지 |
| 10 | C10 | 사실 없는 수식어, 강조, 감탄 금지 |
| 11 | C11 | 확실하지 않으면 "확인 필요". 흐리는 양태 금지 |
| 12 | C12 | 기술 용어는 영어, 일반 외래어는 외래어 표기법 |

### 답변 규칙

| # | 번호 | 규칙 |
|---|---|---|
| 1 | R1 | 결론을 첫 줄에. 서론과 재요약 금지 |
| 2 | R2 | 개조식, 항목은 명사형 종결("분리 완료", "확인 필요") |
| 3 | R3 | 항목 하나는 한 줄 |
| 4 | R4 | 나란한 항목 3개 이상만 불릿 |
| 5 | R5 | 표의 첫 열은 `#` |
| 6 | R6 | 굵은 글씨, 이모지, 헤더 금지. 500자 넘는 보고만 헤더 3개까지 |
| 7 | R7 | 코드, 경로, 명령은 백틱 |
| 8 | R8 | 묻지 않은 대안과 주의사항 금지 |
| 9 | R9 | 인사말, 맺음말, 자기 과정 서술 금지 |
| 10 | R10 | 한국어, 기술 용어는 영어 |
| 11 | R11 | 근거 경로와 PR 링크를 항목에 붙이기 |

### 문서 규칙

| # | 번호 | 규칙 |
|---|---|---|
| 1 | D1 | 완결문. 설명문 "-습니다", 절차문 "-하세요" |
| 2 | D2 | 조사 유지. 본문을 "-함", "-음"으로 끝내지 않기 |
| 3 | D3 | 개념 용어는 처음 쓸 때 풀이 |
| 4 | D4 | 제목은 두 문장 이상을 덮을 때만 |
| 5 | D5 | 절차는 번호 목록, 항목마다 동작 하나 |
| 6 | D6 | 커밋과 PR 제목은 레포 관행, PR 본문은 이유, 내용, 확인 방법 순 |

## 린터

린터는 Python 3.9 이상의 표준 라이브러리만 씁니다. 다음 순서로 실행하세요:

1. 셸에서 레포 최상위 디렉터리로 이동하세요.
2. 문서를 확인하려면 파일 경로를 넘기세요:

   ```bash
   PYTHONPATH=src python3 -m asd_ste100_ko 문서.md
   ```

3. 답변을 확인하려면 `--type reply`를 붙이고 답변을 stdin으로 넘기세요:

   ```bash
   PYTHONPATH=src python3 -m asd_ste100_ko --type reply - < 답변.txt
   ```

출력은 JSON입니다. `hits`의 항목마다 줄 번호, 규칙 번호, 강도, 문구가 있습니다. 다음은 답변 한 줄을 확인한 출력의 앞부분입니다:

```json
{
  "errors_total": 4,
  "warnings_total": 0,
  "hits": [
    {
      "line": 1,
      "rule": "C9",
      "check": "em_dash",
      "severity": "error",
      "text": "! **결론**적으로 — 완료했습니다."
    }
  ],
  "visible_total": 3
}
```

위 예시는 `hits`의 첫 항목만 보입니다. 실제 출력의 `hits`에는 위반 4건이 모두 있습니다. 문서는 `errors_total`이 0이어야 합니다. 답변은 `visible_total`이 0이어야 합니다. `--gate error`를 붙인 린터는 오류를 찾으면 종료 코드 1로 끝납니다.

slop 목록은 `data/slop.json`에 있습니다. `references/slop-list.md`는 같은 목록을 표로 보입니다. 단어 통일표는 `data/word-swaps.json`에 있습니다. `references/word-swaps.md`는 같은 표를 보입니다.

## 개발

테스트는 레포 최상위 디렉터리에서 실행하세요.

1. Node.js 테스트를 실행하세요:

   ```bash
   node --test src/hooks/
   ```

2. Python 테스트를 실행하세요:

   ```bash
   python3 -m unittest discover -s src/hooks -p 'test_*.py'
   ```

Python 테스트는 `evals/samples/`의 예시도 확인합니다. 린터는 준수 예시에서 위반 0건을 내야 합니다. 위반 예시에서는 `evals/samples/expected.json`의 건수를 내야 합니다. 이 README와 `SKILL.md`에서도 린터는 오류 0건을 내야 합니다.

## 출처

- ASD-STE100 Simplified Technical English: 규칙의 원칙을 가져왔습니다. 명세 원문은 옮기지 않았습니다.

자세한 출처는 [`NOTICE`](NOTICE)에 있습니다. 라이선스는 MIT입니다.
