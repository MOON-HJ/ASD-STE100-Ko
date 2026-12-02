# 에이전트 지침

이 레포에서 한국어 글을 쓰거나 고치면 작업 트리의 [`skills/asd-ste100-ko/SKILL.md`](skills/asd-ste100-ko/SKILL.md)를 따르세요. 플러그인을 설치했어도 작업 트리의 파일을 따르세요. 이 레포의 변경은 규칙 자체를 바꾸기 때문입니다.

## 레포 지도

- `skills/asd-ste100-ko/`: 스킬 원문과 참고 파일
- `prompts/system-prompt.md`: SessionStart 훅이 넣는 축약 규칙 블록
- `output-styles/asd-ste100-ko.md`: 출력 스타일. 본문은 축약 규칙 블록과 같습니다.
- `src/hooks/`: SessionStart 훅, 점검 훅, 테스트
- `src/asd_ste100_ko/`: 린터
- `data/`: slop 목록과 단어 통일표의 JSON
- `evals/samples/`: 린터 테스트용 준수 예시와 위반 예시
- `.claude-plugin/`, `.codex-plugin/`, `.agents/plugins/`: 플러그인 매니페스트와 마켓플레이스 목록

## 함께 고칠 파일

다음 파일은 짝을 이룹니다. 한쪽을 고치면 다른 쪽도 고치세요:

1. `prompts/system-prompt.md`의 블록과 `output-styles/asd-ste100-ko.md`의 본문
2. `data/slop.json`과 `skills/asd-ste100-ko/references/slop-list.md`
3. `data/word-swaps.json`과 `skills/asd-ste100-ko/references/word-swaps.md`
4. `SKILL.md`의 규칙 번호와 `references/rule-catalog.md`, README의 규칙 요약표
5. 린터의 검사 결과가 바뀌면 `evals/samples/expected.json`

1번부터 3번은 테스트가 일치를 확인합니다. 4번은 직접 맞추세요.

## 코드 제약

- 훅과 린터는 의존성을 쓰지 마세요. Node.js 훅은 내장 모듈만 씁니다. Python 코드는 표준 라이브러리만 씁니다.
- Python 코드는 3.9에서 동작해야 합니다. `match` 문과 `X | None` 타입 표기를 쓰지 마세요.
- SessionStart 훅의 출력은 9,500자 이하여야 합니다.
- 점검 훅은 작업을 막지 않습니다. Stop 훅은 항상 종료 코드 0으로 끝납니다.

## 확인

변경을 올리기 전에 레포 최상위에서 다음 명령을 실행하세요:

```bash
node --test src/hooks/
python3 -m unittest discover -s src/hooks -p 'test_*.py'
claude plugin validate .
```

커밋 메시지와 PR 제목은 영어 conventional commits로 쓰세요.
