# mstack · Moonpa Stack

여러 개인 프로젝트에서 Codex와 Claude Code에 설치해 쓰는 개발 도구다. 로렌 탄의 [pstack 0.15.36](https://github.com/cursor/plugins/tree/bb68f2365eceafa0cb2d253112f675acf5f144cc/pstack)을 기반으로 한다. [원본 MIT 라이선스](plugins/mstack/skills/mstack/upstream/pstack/LICENSE)를 함께 둔다.

개인 프로젝트에서 코드 조사, 버그 수정, 기능 설계 등을 요청하면 기본 스킬 [`moonpa-mode`](plugins/mstack/skills/moonpa-mode/SKILL.md)가 자동으로 선택된다. 직접 실행하려면 Codex에서 `$`를 입력해 `mstack:moonpa-mode`를 선택하거나 Claude Code에서 `/mstack:moonpa-mode`를 입력한 뒤 요청을 적는다. 두 호출 방식 모두 현재 도구의 어댑터와 패키지의 pstack 플레이북을 사용한다.

조사·구현·리뷰 위임에 쓸 모델과 추론 강도를 확인하려면 Codex에서 `$mstack:setup-mstack`을 선택하거나 Claude Code에서 `/mstack:setup-mstack`을 입력한다. `set <role> <model> <effort>`로 설정하고 `clear <role>`로 세션 설정 상속을 복원한다. 역할 이름은 `investigation`, `implementation`, `review`다. [프로필 파일](plugins/mstack/skills/mstack/references/model-profiles.md)은 도구별 사용자 설정 디렉터리에 저장되며 플러그인 업데이트 후에도 유지된다.

## 설치와 업데이트

비공개 `y2gcoder/mstack` 저장소에 접근할 수 있는 Git 인증이 필요하다. HTTPS Git credential helper가 대화형 입력 없이 자격 증명을 제공하도록 설정한다. macOS의 Codex CLI `0.172.0`과 Claude Code `2.1.333`에서 아래 명령을 확인했다.

### Codex

```sh
codex plugin marketplace add https://github.com/y2gcoder/mstack.git --ref main
codex plugin add mstack@mstack
```

업데이트는 `codex plugin marketplace upgrade mstack`을 실행한다. 이 명령은 마켓플레이스와 설치된 플러그인 캐시를 갱신한다.

### Claude Code

```sh
claude plugin marketplace add https://github.com/y2gcoder/mstack.git
claude plugin install mstack@mstack
```

업데이트는 마켓플레이스를 갱신한 뒤 플러그인에 적용한다.

```sh
claude plugin marketplace update mstack
claude plugin update mstack@mstack
```

설치나 업데이트를 마치면 새 세션을 시작한다. 첫 릴리스의 기능과 검증 범위는 [개발 개요](docs/00-brief.md)에 있다.

## 로컬 개발

```sh
mise run setup
mise run doctor
claude plugin validate ./plugins/mstack
claude plugin validate .
```

임시 Claude Code 세션에는 `claude --plugin-dir ./plugins/mstack`으로 로드할 수 있다.
