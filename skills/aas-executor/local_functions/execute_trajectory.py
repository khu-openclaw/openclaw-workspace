"""
ExecuteTrajectory 스킬 실행기
사전 정의된 궤적을 실행합니다.
"""

from typing import Dict, List
from base_executor import BaseExecutor

class ExecuteTrajectoryExecutor:
    """ExecuteTrajectory 스킬 실행기"""
    
    def __init__(self, executor: BaseExecutor):
        """
        초기화
        
        Args:
            executor: BaseExecutor 인스턴스
        """
        self.executor = executor
    
    def execute(self, waypoints: List[Dict], 
                speed: float = 0.5,
                blend_radius: float = 0.0) -> Dict:
        """
        정의된 웨이포인트를 경유하며 이동
        
        Args:
            waypoints: [{'x': float, 'y': float, 'z': float}, ...] 형태의 웨이포인트 리스트
            speed: 이동 속도 (0-1, 기본값: 0.5)
            blend_radius: 웨이포인트 블렌딩 반경 (mm)
            
        Returns:
            실행 결과 딕셔너리
        """
        try:
            # 상태 업데이트: Running
            self.executor.update_status("Running")
            
            # 궤적 검증
            if not waypoints or len(waypoints) < 2:
                raise ValueError("최소 2 개 이상의 웨이포인트가 필요합니다.")
            
            for wp in waypoints:
                if not all(key in wp for key in ['x', 'y', 'z']):
                    raise ValueError("각 웨이포인트는 x, y, z 좌표를 가져야 합니다.")
            
            # 실제 로봇 제어 로직 (여기에 실제 구현 필요)
            # 예를 들어:
            # robot.move_joint(waypoints, speed=speed, blend_radius=blend_radius)
            
            # 시뮬레이션 응답
            result = {
                "action": "execute_trajectory",
                "waypoints_count": len(waypoints),
                "waypoints": waypoints,
                "speed": speed,
                "blend_radius": blend_radius,
                "status": "success"
            }
            
            # 상태 업데이트: Idle
            self.executor.update_status("Idle")
            
            return self.executor.response(
                "completed",
                f"궤적 실행 완료 ({len(waypoints)} 개 웨이포인트 통과)"
            )
            
        except Exception as e:
            # 상태 업데이트: Error
            self.executor.update_status("Error")
            
            return self.executor.response(
                "failed",
                f"궤적 실행 실패: {str(e)}"
            )
