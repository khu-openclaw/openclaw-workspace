"""
AAS Manager - Asset Administration Shell 생성 및 업데이트 모듈
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path

# 유틸리티 임포트
import sys
sys.path.append(str(Path(__file__).parent))

from utils.aas_validator import validate_aas, validate_submodel_element

# 템플릿 경로
TEMPLATE_DIR = Path(__file__).parent / "templates"

def create_aas(
    asset_id: str,
    asset_type: str = "robot",
    skills: Optional[List[str]] = None,
    status: str = "Idle",
    custom_fields: Optional[Dict] = None
) -> Dict:
    """
    새로운 AAS 생성
    
    Args:
        asset_id: 자산 식별자 (예: "UR3_02")
        asset_type: 자산 타입 (robot, camera, sensor 등)
        skills: 포함할 스킬 목록
        status: 초기 상태
        custom_fields: 추가 사용자 정의 필드
        
    Returns:
        생성된 AAS 딕셔너리
    """
    # 템플릿 로드
    template_path = TEMPLATE_DIR / "robot_aas_template.json"
    if not template_path.exists():
        raise FileNotFoundError(f"템플릿 파일을 찾을 수 없습니다: {template_path}")
    
    with open(template_path, 'r', encoding='utf-8') as f:
        aas_data = json.load(f)
    
    # 기본 필드 설정
    aas_data["idShort"] = asset_id
    aas_data["id"] = f"https://example.com/ids/aas/{asset_id.replace(' ', '_')}"
    
    # 스킬 설정
    if skills:
        skills_collection = next(
            (elem for elem in aas_data["submodelElements"] if elem["idShort"] == "Skills"),
            None
        )
        if skills_collection:
            skills_collection["value"] = []
            for skill in skills:
                skills_collection["value"].append({
                    "idShort": skill,
                    "valueType": "xs:string",
                    "value": f"Executes {skill} operation",
                    "modelType": "Property"
                })
    
    # 상태 설정
    status_collection = next(
        (elem for elem in aas_data["submodelElements"] if elem["idShort"] == "Status"),
        None
    )
    if status_collection:
        for elem in status_collection["value"]:
            if elem["idShort"] == "OperationalState":
                elem["value"] = status
            elif elem["idShort"] == "LastUpdateTime":
                elem["value"] = datetime.utcnow().isoformat() + "Z"
    
    # 사용자 정의 필드 추가
    if custom_fields:
        for key, value in custom_fields.items():
            # 루트 레벨 필드 추가
            if "." not in key:
                aas_data[key] = value
    
    # 유효성 검사
    is_valid, errors = validate_aas(aas_data)
    if not is_valid:
        raise ValueError(f"AAS 생성 실패: {errors}")
    
    return aas_data

def update_aas(
    aas_data: Dict,
    changes: Dict[str, Any]
) -> Dict:
    """
    기존 AAS 업데이트
    
    Args:
        aas_data: 업데이트할 AAS 데이터
        changes: 변경 사항 (예: {"Status.OperationalState": "Running"})
        
    Returns:
        업데이트된 AAS 데이터
    """
    import copy
    updated_aas = copy.deepcopy(aas_data)
    
    for path, value in changes.items():
        parts = path.split(".", 1)
        
        if len(parts) == 1:
            # 루트 레벨 필드
            updated_aas[parts[0]] = value
        else:
            # 중첩 필드
            parent_path, child_path = parts
            parent = None
            
            # 서브모델 요소 찾기
            for elem in updated_aas.get("submodelElements", []):
                if elem.get("idShort") == parent_path:
                    parent = elem
                    break
            
            if parent and "value" in parent:
                for child_elem in parent["value"]:
                    if child_elem.get("idShort") == child_path:
                        child_elem["value"] = value
                        break
    
    # 유효성 검사
    is_valid, errors = validate_aas(updated_aas)
    if not is_valid:
        raise ValueError(f"AAS 업데이트 실패: {errors}")
    
    # 업데이트 타임스탬프 갱신
    if "Status.LastUpdateTime" in changes or any("." in k and k.startswith("Status") for k in changes):
        status_collection = next(
            (elem for elem in updated_aas["submodelElements"] if elem["idShort"] == "Status"),
            None
        )
        if status_collection:
            for elem in status_collection["value"]:
                if elem["idShort"] == "LastUpdateTime":
                    elem["value"] = datetime.utcnow().isoformat() + "Z"
                    break
    
    return updated_aas

def save_aas(aas_data: Dict, filepath: str) -> None:
    """
    AAS 데이터를 JSON 파일로 저장
    
    Args:
        aas_data: 저장할 AAS 데이터
        filepath: 저장 경로
    """
    # 유효성 검사
    is_valid, errors = validate_aas(aas_data)
    if not is_valid:
        raise ValueError(f"저장 실패: 유효하지 않은 AAS - {errors}")
    
    # 디렉토리 생성 (디렉토리명이 있는 경우만)
    dir_path = os.path.dirname(filepath)
    if dir_path:
        os.makedirs(dir_path, exist_ok=True)
    
    # JSON 저장
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(aas_data, f, indent=2, ensure_ascii=False)

def load_aas(filepath: str) -> Dict:
    """
    JSON 파일에서 AAS 로드
    
    Args:
        filepath: 로드할 파일 경로
        
    Returns:
        로드된 AAS 데이터
    """
    is_valid, data = validate_json_file(filepath)
    if not is_valid:
        raise ValueError(f"AAS 로드 실패: {data}")
    return data

def add_skill(aas_data: Dict, skill_name: str, description: str) -> Dict:
    """
    AAS 에 새로운 스킬 추가
    
    Args:
        aas_data: 업데이트할 AAS 데이터
        skill_name: 스킬 이름
        description: 스킬 설명
        
    Returns:
        업데이트된 AAS 데이터
    """
    # 복사본 생성
    updated_aas = aas_data.copy()
    
    # Skills 컬렉션 찾기
    skills_collection = next(
        (elem for elem in updated_aas["submodelElements"] if elem["idShort"] == "Skills"),
        None
    )
    
    if not skills_collection:
        raise ValueError("AAS 에 Skills 컬렉션이 없습니다.")
    
    # 이미 존재하는지 확인
    existing_skills = [s["idShort"] for s in skills_collection["value"]]
    if skill_name in existing_skills:
        raise ValueError(f"스킬 이미 존재: {skill_name}")
    
    # 새 스킬 추가
    skills_collection["value"].append({
        "idShort": skill_name,
        "valueType": "xs:string",
        "value": description,
        "modelType": "Property"
    })
    
    # 업데이트 타임스탬프 갱신
    return update_aas(updated_aas, {"Status.LastUpdateTime": datetime.utcnow().isoformat() + "Z"})

def remove_skill(aas_data: Dict, skill_name: str) -> Dict:
    """
    AAS 에서 스킬 제거
    
    Args:
        aas_data: 업데이트할 AAS 데이터
        skill_name: 제거할 스킬 이름
        
    Returns:
        업데이트된 AAS 데이터
    """
    import copy
    updated_aas = copy.deepcopy(aas_data)
    
    # Skills 컬렉션 찾기
    skills_collection = next(
        (elem for elem in updated_aas["submodelElements"] if elem["idShort"] == "Skills"),
        None
    )
    
    if not skills_collection:
        raise ValueError("AAS 에 Skills 컬렉션이 없습니다.")
    
    # 스킬 제거
    initial_count = len(skills_collection["value"])
    skills_collection["value"] = [
        s for s in skills_collection["value"] if s["idShort"] != skill_name
    ]
    
    if len(skills_collection["value"]) == initial_count:
        raise ValueError(f"스킬을 찾을 수 없습니다: {skill_name}")
    
    # 업데이트 타임스탬프 갱신
    return update_aas(updated_aas, {"Status.LastUpdateTime": datetime.utcnow().isoformat() + "Z"})

def get_aas_status(aas_data: Dict) -> Dict:
    """
    AAS 상태 정보 가져오기
    
    Args:
        aas_data: AAS 데이터
        
    Returns:
        상태 정보 딕셔너리
    """
    status_collection = next(
        (elem for elem in aas_data["submodelElements"] if elem["idShort"] == "Status"),
        None
    )
    
    if not status_collection:
        return {}
    
    status = {}
    for elem in status_collection["value"]:
        status[elem["idShort"]] = elem["value"]
    
    return status

def get_available_skills(aas_data: Dict) -> List[str]:
    """
    사용 가능한 스킬 목록 가져오기
    
    Args:
        aas_data: AAS 데이터
        
    Returns:
        스킬 이름 목록
    """
    skills_collection = next(
        (elem for elem in aas_data["submodelElements"] if elem["idShort"] == "Skills"),
        None
    )
    
    if not skills_collection:
        return []
    
    return [s["idShort"] for s in skills_collection["value"]]
