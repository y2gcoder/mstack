# Moonpa Stack 첫 릴리스

여러 개인 프로젝트에서 로렌 탄의 엔지니어링 플레이북을 Codex와 Claude Code에 설치해 쓰고, 검증된 버전으로 업데이트할 수 있게 한다. 작업 대상 프로젝트의 기술 스택과 지침에 따라 검증 절차를 실행한다. 첫 릴리스에서 공통 작업 방식과 도구별 설정을 갖추고, 이후 실제 사용 사례를 바탕으로 개인화한다.

첫 릴리스 뒤 사용 범위를 회사 저장소까지 넓혔다. 아래 동작 범위와 릴리스 확인 항목은 첫 릴리스 기준이다. 현재 구조와 스킬 호출 방식은 [ADR-0001](adr/0001-core-and-project-adapters.md)과 [ADR-0009](adr/0009-explicit-skill-invocation.md)에 정리했다.

## 동작 범위

- `moonpa-mode`는 기본 작업 진입점이다. 명령어로 직접 부를 수 있고 개인 프로젝트의 관련 작업에서는 요청 내용으로 자동 선택된다.
- `setup-mstack`은 직접 호출할 때 실행한다. 현재 도구가 지원하는 모델과 추론 강도를 확인해 [세부 역할과 패널](../plugins/mstack/skills/mstack/references/model-profiles.md)을 설정한다. 비어 있는 역할과 패널은 현재 런타임에서 확인한 역할별 기본값을 쓴다. Arena 교차 판정은 기본 또는 저장된 후보 풀에서 적격 판정자가 실행될 때 진행한다. Codex와 Claude Code의 프로필은 별도로 관리하며 패키지 업데이트 뒤에도 유지된다.
- `create-verification-skill`은 pstack 원본 절차를 유지한다. 저장소의 실행 방법을 조사하고 프로젝트별 `verify-<app>` 스킬과 기능 목록을 만든 뒤 실제로 실행해 검증한다. 생성 경로와 실행 도구는 도구와 대상 프로젝트에 맞춘다.
- 두 마켓플레이스가 같은 패키지를 참조한다. 공통 원본의 첫 버전은 pstack `0.15.36`, 커밋 `bb68f2365eceafa0cb2d253112f675acf5f144cc`다.

## 릴리스 확인

개발 체크아웃이 없는 환경에서 두 도구의 설치, 평소 요청에서의 자동 활성화, `moonpa-mode` 명시 호출, `setup-mstack` 설정 저장과 다음 버전 업데이트를 확인한다. 설정에서 선택한 역할이 실제 위임에 적용되는지와 `create-verification-skill`이 실제 검증을 마치는지도 확인한다.

## 현재 기준

`v0.1.0` 패키지는 `moonpa-mode` 작업 진입점, Codex·Claude Code 어댑터, `setup-mstack` 모델 설정을 포함한다. 두 도구에서 `moonpa-mode`를 통해 `create-verification-skill`을 실행해 샘플 프로젝트의 검증 스킬을 생성하고 호출했다. [검증 결과](https://github.com/y2gcoder/mstack/issues/4)
