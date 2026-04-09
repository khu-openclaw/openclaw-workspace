"""
Integration Tests - AAS Manager + Executor 통합 테스트
"""

import json
import sys
from pathlib import Path

# 프로젝트 경로 추가 (skills 디렉토리 루트)
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from aas_manager.main import create_aas, save_aas, load_aas
from aas_executor.input_agent import AASExecutor

def run_integration_test():
    """전체 워크플로우 테스트"""
    print("=" * 60)
    print("🔄 AAS Manager + Executor 통합 테스트 시작")
    print("=" * 60)
    
    # 1. AAS 생성
    print("\n1️⃣ AAS 생성")
    try:
        new_aas = create_aas(
            asset_id="INTEGRATION_TEST",
            asset_type="robot",
            skills=["MoveToPosition", "ExecuteTrajectory"],
            status="Idle",
            custom_fields={"firmware_version": "1.0.0"}
        )
        print(f"   ✅ 생성: {new_aas['idShort']}")
        print(f"   📋 스킬: {new_aas['submodelElements'][0]['value']}")
    except Exception as e:
        print(f"   ❌ 생성 실패: {e}")
        return False
    
    # 2. AAS 저장
    print("\n2️⃣ AAS 저장")
    try:
        save_aas(new_aas, "test_integration_aas.json")
        print("   ✅ 저장 완료")
    except Exception as e:
        print(f"   ❌ 저장 실패: {e}")
        return False
    
    # 3. AAS 로드
    print("\n3️⃣ AAS 로드")
    try:
        loaded_aas = load_aas("test_integration_aas.json")
        print(f"   ✅ 로드: {loaded_aas['idShort']}")
    except Exception as e:
        print(f"   ❌ 로드 실패: {e}")
        return False
    
    # 4. Executor 초기화
    print("\n4️⃣ Executor 초기화")
    try:
        executor = AASExecutor("test_integration_aas.json")
        print(f"   ✅ Agent: {executor.agent_name}")
        print(f"   🛠️ Skills: {executor.get_available_skills()}")
        print(f"   📊 상태: {executor.get_status()}")
    except Exception as e:
        print(f"   ❌ 초기화 실패: {e}")
        return False
    
    # 5. 스킬 실행 테스트
    print("\n5️⃣ 스킬 실행 테스트 (MoveToPosition)")
    try:
        result = executor.execute_skill("MoveToPosition", {
            "x": 100,
            "y": 150,
            "z": 75,
            "speed": 0.8,
            "coordinate_system": "world"
        })
        print(f"   ✅ 결과: {result}")
        print(f"   📊 상태: {executor.get_status()}")
    except Exception as e:
        print(f"   ❌ 실행 실패: {e}")
        return False
    
    # 6. 스킬 실행 테스트 (ExecuteTrajectory)
    print("\n6️⃣ 스킬 실행 테스트 (ExecuteTrajectory)")
    try:
        result = executor.execute_skill("ExecuteTrajectory", {
            "waypoints": [
                {"x": 0, "y": 0, "z": 100},
                {"x": 50, "y": 50, "z": 100},
                {"x": 100, "y": 100, "z": 100}
            ],
            "speed": 0.3,
            "blend_radius": 0.0
        })
        print(f"   ✅ 결과: {result}")
        print(f"   📊 상태: {executor.get_status()}")
    except Exception as e:
        print(f"   ❌ 실행 실패: {e}")
        return False
    
    # 7. 오류 상황 테스트
    print("\n7️⃣ 오류 상황 테스트 (존재하지 않는 스킬)")
    try:
        result = executor.execute_skill("InvalidSkill", {})
        print(f"   ✅ 예상된 오류 응답: {result}")
    except Exception as e:
        print(f"   ❌ 오류 처리 실패: {e}")
        return False
    
    # 8. 최종 상태 확인
    print("\n8️⃣ 최종 상태 확인")
    final_status = executor.get_status()
    print(f"   📊 OperationalState: {final_status.get('OperationalState')}")
    print(f"   📊 LastUpdateTime: {final_status.get('LastUpdateTime')}")
    
    # 정리
    print("\n" + "=" * 60)
    print("🎉 통합 테스트 성공!")
    print("=" * 60)
    
    # 임시 파일 삭제
    try:
        Path("test_integration_aas.json").unlink()
        print("   🗑️ 임시 파일 정리 완료")
    except:
        pass
    
    return True

if __name__ == "__main__":
    success = run_integration_test()
    sys.exit(0 if success else 1)
