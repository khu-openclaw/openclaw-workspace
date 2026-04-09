"""
Base Executor - AAS 스킬 실행을 위한 기본 클래스
"""

import json
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path

class BaseExecutor:
    """AAS 기반 실행 기본 클래스"""
    
    def __init__(self, aas_filepath: str):
        """
        초기화
        
        Args:
            aas_filepath: AAS JSON 파일 경로
        """
        self.aas_filepath = aas_filepath
        self.aas_data = self._load_aas(aas_filepath)
        self.agent_name = self.aas_data.get("idShort", "Unknown")
        
    def _load_aas(self, filepath: str) -> Dict:
        """AAS 파일 로드"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(f"AAS 파일을 찾을 수 없습니다: {filepath}")
        except json.JSONDecodeError as e:
            raise ValueError(f"AAS 파일 파싱 오류: {e}")
    
    def get_status(self) -> Dict:
        """현재 상태 반환"""
        status_collection = next(
            (elem for elem in self.aas_data.get("submodelElements", []) 
             if elem.get("idShort") == "Status"),
            None
        )
        
        if not status_collection:
            return {}
        
        status = {}
        for elem in status_collection.get("value", []):
            status[elem["idShort"]] = elem["value"]
        
        return status
    
    def update_status(self, state: Optional[str] = None) -> None:
        """상태 업데이트"""
        status_collection = next(
            (elem for elem in self.aas_data.get("submodelElements", []) 
             if elem.get("idShort") == "Status"),
            None
        )
        
        if not status_collection:
            return
        
        for elem in status_collection.get("value", []):
            if elem["idShort"] == "OperationalState" and state:
                elem["value"] = state
            elif elem["idShort"] == "LastUpdateTime":
                elem["value"] = datetime.utcnow().isoformat() + "Z"
    
    def get_available_skills(self) -> List[str]:
        """사용 가능한 스킬 목록 반환"""
        skills_collection = next(
            (elem for elem in self.aas_data.get("submodelElements", []) 
             if elem.get("idShort") == "Skills"),
            None
        )
        
        if not skills_collection:
            return []
        
        return [s["idShort"] for s in skills_collection.get("value", [])]
    
    def execute_skill(self, skill_name: str, parameters: Dict) -> Dict:
        """
        스킬 실행 (구체적 구현은 서브클래스에서)
        
        Args:
            skill_name: 실행할 스킬 이름
            parameters: 스킬 파라미터
            
        Returns:
            실행 결과 딕셔너리
        """
        raise NotImplementedError("서브클래스에서 구현해야 합니다.")
    
    def response(self, status: str, message: str) -> Dict:
        """표준 응답 형식 생성"""
        return {
            "agent_name": self.agent_name,
            "status": status,
            "message": message
        }
