# mstack · Moonpa Stack

여러 개인 프로젝트에서 Codex와 Claude Code에 설치해 쓰는 개발 도구다. 로렌 탄의 [pstack 0.15.36](https://github.com/cursor/plugins/tree/bb68f2365eceafa0cb2d253112f675acf5f144cc/pstack)을 기반으로 한다. [원본 MIT 라이선스](plugins/mstack/skills/mstack/upstream/pstack/LICENSE)를 함께 둔다.

공통 스킬과 도구별 어댑터는 [`plugins/mstack/skills/mstack/`](plugins/mstack/skills/mstack/)에 있다. 설치·업데이트 목표와 첫 릴리스 범위는 [개발 개요](docs/00-brief.md)에 있다.

## 로컬 개발

```sh
mise run setup
mise run doctor
claude plugin validate ./plugins/mstack
claude plugin validate .
```

임시 Claude Code 세션에는 `claude --plugin-dir ./plugins/mstack`으로 로드할 수 있다. 로컬 패키지에는 현재 `mstack` 진입점이 들어 있다.
