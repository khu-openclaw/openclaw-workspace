"""
AAS Executor - Physical Agent 실행기
서버 LLM 의 지시를 받아 AAS 에 정의된 스킬을 실행합니다.
"""

import json
import sys
from pathlib import Path
from typing import Dict, Any

# 로컬 함수 모듈 임포트
sys.path.append(str(Path(__file__).parent / "local_functions"))

from local_functions.base_executor import BaseExecutor
from local_functions.move_to_position import MoveToPositionExecutor
from local_functions.execute_trajectory import ExecuteTrajectoryExecutor

class AASExecutor(BaseExecutor):
    """AAS 기반 Physical Agent 실행기"""
    
    def __init__(self, aas_filepath: str):
        """
        초기화
        
        Args:
            aas_filepath: AAS JSON 파일 경로
        """
        super().__init__(aas_filepath)
        self._init_executors()
    
    def _init_executors(self):
        """사용 가능한 실행기 초기화"""
        self._executors = {}
        
        for skill_name in self.get_available_skills():
            if skill_name == "MoveToPosition":
                self._executors["MoveToPosition"] = MoveToPositionExecutor(self)
            elif skill_name == "ExecuteTrajectory":
                self._executors["ExecuteTrajectory"] = ExecuteTrajectoryExecutor(self)
    
    def execute_skill(self, skill_name: str, parameters: Dict) -> Dict:
        """
        지정된 스킬 실행
        
        Args:
            skill_name: 실행할 스킬 이름 (AAS 의 idShort 와 일치해야 함)
            parameters: 스킬 파라미터 딕셔너리
            
        Returns:
            실행 결과 딕셔너리
        """
        if skill_name not in self._executors:
            return self.response(
                "failed",
                f"알 수 없는 스킬: {skill_name}. 사용 가능한 스킬: {self.get_available_skills()}"
            )
        
        try:
            executor = self._executors[skill_name]
            
            # 동적 함수 호출 (execute 메서드 매개변수에 따라)
            if skill_name == "MoveToPosition":
                return executor.execute(
                    x=parameters.get("x", 0),
                    y=parameters.get("y", 0),
                    z=parameters.get("z", 0),
                    speed=parameters.get("speed", 0.5),
                    coordinate_system=parameters.get("coordinate_system", "world")
                )
            elif skill_name == "ExecuteTrajectory":
                return executor.execute(
                    waypoints=parameters.get("waypoints", []),
                    speed=parameters.get("speed", 0.5),
                    blend_radius=parameters.get("blend_radius", 0.0)
                )
            else:
                return self.response(
                    "failed",
                    f"구현되지 않은 스킬: {skill_name}"
                )
                
        except Exception as e:
            self.update_status("Error")
            return self.response(
                "failed",
                f"실행 중 오류: {str(e)}"
            )
    
    def handle_instruction(self, instruction: Dict) -> Dict:
        """
        서버 LLM 의 지시 처리
        
        Args:
            instruction: 지시 딕셔너리
                예: {"delegated_step": "MoveToPosition", "task_parameters": {"x": 100, ...}}
        
        Returns:
            실행 결과 딕셔너리
        """
        try:
            skill_name = instruction.get("delegated_step")
            parameters = instruction.get("task_parameters", {})
            
            if not skill_name:
                return self.response(
                    "failed",
                    "지시에 'delegated_step'이 없습니다."
                )
            
            return self.execute_skill(skill_name, parameters)
            
        except Exception as e:
            self.update_status("Error")
            return self.response(
                "failed",
                f"지시 처리 실패: {str(e)}"
            )

def main():
    """메인 실행 함수 (테스트용)"""
    # AAS 파일 경로
    aas_file = Path(__file__).parent / "agent_AAS.json"
    
    if not aas_file.exists():
        print(f"에러: AAS 파일을 찾을 수 없습니다: {aas_file}")
        return
    
    # 실행기 초기화
    executor = AASExecutor(str(aas_file))
    
    print(f"=== Agent: {executor.agent_name} ===")
    print(f"사용 가능한 스킬: {executor.get_available_skills()}")
    print(f"현재 상태: {executor.get_status()}")
    
    # 테스트 지시
    test_instructions = [
        {
            "delegated_step": "MoveToPosition",
            "task_parameters": {
                "x": 100,
                "y": 200,
                "z": 50,
                "speed": 0.5
            }
        },
        {
            "delegated_step": "ExecuteTrajectory",
            "task_parameters": {
                "waypoints": [
                    {"x": 0, "y": 0, "z": 100},
                    {"x": 50, "y": 50, "z": 100},
                    {"x": 100, "y": 100, "z": 100}
                ],
                "speed": 0.3
            }
        }
    ]
    
    for i, instruction in enumerate(test_instructions, 1):
        print(f"\n--- 지시 {i} 실행 ---")
        result = executor.handle_instruction(instruction)
        print(f"결과: {json.dumps(result, indent=2, ensure_ascii=False)}")
        print(f"현재 상태: {executor.get_status()}")

if __name__ == "__main__":
    main()
