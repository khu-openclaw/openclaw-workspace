# AAS Manager Skill

Asset Administration Shell (AAS) 생성 및 관리 스킬입니다.

## 기능

- **AAS 생성**: 새로운 자산의 AAS 구조 생성
- **AAS 업데이트**: 기존 AAS 수정/갱신
- **AAS 검증**: AAS 구조 유효성 검사
- **템플릿 관리**: 표준 AAS 템플릿 제공

## 사용법

### AAS 생성

```python
from skills.aas_manager import create_aas

# 기본 로봇 AAS 생성
aas = create_aas(
    asset_id="UR3_02",
    asset_type="robot",
    skills=["MoveToPosition", "ExecuteTrajectory"],
    status="Idle"
)
```

### AAS 업데이트

```python
from skills.aas_manager import update_aas

# 기존 AAS 업데이트
updated_aas = update_aas(
    target_id="https://example.com/ids/sm/6481_2032_6052_3700",
    changes={
        "Status.OperationalState": "Running",
        "Status.LastUpdateTime": "2025-06-16T12:00:00Z"
    }
)
```

### AAS 검증

```python
from skills.aas_manager import validate_aas

is_valid, errors = validate_aas(aas_data)
if not is_valid:
    print(f"유효성 검사 실패: {errors}")
```

## 파일 구조

```
aas-manager/
├── SKILL.md
├── main.py              # 주요 함수 (create_aas, update_aas, validate_aas)
├── templates/
│   └── robot_aas_template.json
└── utils/
    └── aas_validator.py # 유효성 검사 로직
```

## AAS 구조 예시

```json
{
  "idShort": "UR3_02",
  "id": "https://example.com/ids/sm/...",
  "kind": "Instance",
  "submodelElements": [
    {
      "idShort": "Skills",
      "value": [...]
    },
    {
      "idShort": "Status",
      "value": [...]
    }
  ]
}
```

## 관련 스킬

- **aas-executor**: 생성된 AAS 기반 실행
- **aas-registry**: AAS 인덱싱 및 검색
