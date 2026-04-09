"""
AAS 유효성 검사기
AAS 구조가 표준에 맞는지 검증합니다.
"""

import json
from typing import Dict, List, Tuple, Any

REQUIRED_FIELDS = [
    "idShort",
    "id",
    "kind"
]

VALID_KINDS = ["Instance", "Model"]

def validate_aas(aas_data: Dict) -> Tuple[bool, List[str]]:
    """
    AAS 데이터 유효성 검사
    
    Args:
        aas_data: 검증할 AAS 딕셔너리
        
    Returns:
        (is_valid, errors): 검증 결과와 오류 목록
    """
    errors = []
    
    if not isinstance(aas_data, dict):
        return False, ["AAS 데이터는 딕셔너리여야 합니다."]
    
    # 필수 필드 검사
    for field in REQUIRED_FIELDS:
        if field not in aas_data:
            errors.append(f"필수 필드 '{field}'가 누락되었습니다.")
    
    # kind 값 검사
    if "kind" in aas_data and aas_data["kind"] not in VALID_KINDS:
        errors.append(f"유효하지 않은 kind 값: {aas_data['kind']}")
    
    # submodelElements 검사
    if "submodelElements" in aas_data:
        if not isinstance(aas_data["submodelElements"], list):
            errors.append("submodelElements 는 리스트여야 합니다.")
        else:
            for i, element in enumerate(aas_data["submodelElements"]):
                if not isinstance(element, dict):
                    errors.append(f"submodelElements[{i}] 는 딕셔너리여야 합니다.")
                elif "idShort" not in element:
                    errors.append(f"submodelElements[{i}] 에 idShort 가 없습니다.")
    
    return len(errors) == 0, errors

def validate_submodel_element(element: Dict, expected_type: str = None) -> Tuple[bool, List[str]]:
    """
    서브모델 요소 유효성 검사
    
    Args:
        element: 검증할 요소 딕셔너리
        expected_type: 기대하는 모델Type (선택사항)
        
    Returns:
        (is_valid, errors): 검증 결과와 오류 목록
    """
    errors = []
    
    if "idShort" not in element:
        errors.append("要素에 idShort 가 없습니다.")
    
    if "modelType" not in element:
        errors.append("要素에 modelType 이 없습니다.")
    elif expected_type and element["modelType"] != expected_type:
        errors.append(f"예상된 modelType: {expected_type}, 실제: {element['modelType']}")
    
    return len(errors) == 0, errors

def validate_json_file(filepath: str) -> Tuple[bool, List[str]]:
    """
    JSON 파일 유효성 검사 및 파싱
    
    Args:
        filepath: JSON 파일 경로
        
    Returns:
        (is_valid, errors_or_data): 검증 결과 또는 파싱된 데이터
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        is_valid, errors = validate_aas(data)
        if is_valid:
            return True, data
        else:
            return False, errors
            
    except json.JSONDecodeError as e:
        return False, [f"JSON 파싱 오류: {str(e)}"]
    except FileNotFoundError:
        return False, [f"파일을 찾을 수 없습니다: {filepath}"]
    except Exception as e:
        return False, [f"오류 발생: {str(e)}"]
