# AAS Executor Skill

Asset Administration Shell (AAS) 기반 실행 스킬입니다.
Physical Agent 가 AAS 에 정의된 스킬을 로컬 함수로 실행합니다.

## 기능

- **AAS 로딩**: JSON 파일에서 AAS 데이터 로드
- **스킬 매핑**: AAS 정의된 스킬을 로컬 함수로 매핑
- **명령 실행**: 서버 LLM 의 지시를 받아 해당 스킬 실행
- **상태 보고**: 실행 결과 및 상태 업데이트

## 사용법

### 초기화

```python
from skills.aas_executor import AASExecutor

# AAS 파일 로드
executor = AASExecutor("agent_AAS.json")
```

### 스킬 실행

```python
# 서버 LLM 의 지시 실행
result = executor.execute_skill(
    skill_name="MoveToPosition",
    parameters={
        "x": 100,
        "y": 200,
        "z": 50
    }
)

print(result)
# {'agent_name': 'UR3_02', 'status': 'completed', 'message': 'Moved to position (100, 200, 50)'}
```

### 상태 확인

```python
# 현재 상태 확인
status = executor.get_status()
print(status)
# {'OperationalState': 'Idle', 'LastUpdateTime': '2025-06-16T00:24:41.139031Z'}
```

### 사용 가능한 스킬 조회

```python
# 사용 가능한 스킬 목록
skills = executor.get_available_skills()
print(skills)
# ['MoveToPosition', 'ExecuteTrajectory']
```

## 파일 구조

```
aas-executor/
├── SKILL.md
├── input_agent.py      # 메인 실행기 (서버 LLM 지시 수신)
├── agent_AAS.json      # AAS 정의 파일
└── local_functions/
    ├── move_to_position.py
    ├── execute_trajectory.py
    └── base_executor.py
```

## AAS 매핑 규칙

AAS 의 `Skills` 컬렉션은 로컬 함수 이름과 매핑됩니다:

| AAS idShort | 로컬 함수 | 매핑 파일 |
|------------|----------|----------|
| MoveToPosition | `move_to_position()` | `local_functions/move_to_position.py` |
| ExecuteTrajectory | `execute_trajectory()` | `local_functions/execute_trajectory.py` |

## 서버 LLM 지시 형식

서버 LLM 은 다음 형식으로 지시를 보냅니다:

```json
{
  "delegated_step": "Move the arm to position (100, 200, 50)",
  "task_parameters": {
    "x": 100,
    "y": 200,
    "z": 50
  }
}
```

## 응답 형식

```json
{
  "agent_name": "UR3_02",
  "status": "completed",
  "message": "Moved to position (100, 200, 50)"
}
```

## 상태 관리

AAS 의 `Status` 컬렉션을 통해 실시간 상태를 관리합니다:

- `OperationalState`: Idle, Running, Paused, Error
- `LastUpdateTime`: 마지막 업데이트 시간

## 관련 스킬

- **aas-manager**: AAS 생성/관리
- **aas-registry**: AAS 인덱싱 및 검색
