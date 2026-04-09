#!/usr/bin/env python3
"""
간단 통합 테스트 - AAS Manager + Executor
이 스크립트는 aas-manager 디렉토리에서 실행됩니다
"""

import json
import sys
from pathlib import Path

# 현재 디렉토리에서 main 임포트
from main import create_aas, save_aas, load_aas

# aas-executor 경로 추가 (한 단계 위로)
sys.path.insert(0, str(Path(__file__).parent.parent / "aas-executor"))
from input_agent import AASExecutor

def run_simple_test():
    print("=" * 60)
    print("🔄 간단한 통합 테스트 시작")
    print("=" * 60)
    
    try:
        # 1. AAS 생성
        print("\n1️⃣ AAS 생성")
        test_aas = create_aas(
            asset_id="SIMPLE_TEST",
            skills=["MoveToPosition", "ExecuteTrajectory"]
        )
        print(f"   ✅ 생성: {test_aas['idShort']}")
        print(f"   📋 스킬: {[s['idShort'] for s in test_aas['submodelElements'][0]['value']]}")
        
        # 2. AAS 저장
        print("\n2️⃣ AAS 저장")
        save_aas(test_aas, "simple_test_aas.json")
        print("   ✅ 저장 완료")
        
        # 3. Executor 로 연결
        print("\n3️⃣ Executor 로 연결")
        executor = AASExecutor("simple_test_aas.json")
        print(f"   ✅ Agent: {executor.agent_name}")
        print(f"   🛠️ Skills: {executor.get_available_skills()}")
        
        # 4. 스킬 실행
        print("\n4️⃣ 스킬 실행 (MoveToPosition)")
        result = executor.execute_skill("MoveToPosition", {
            "x": 100,
            "y": 150,
            "z": 75
        })
        print(f"   ✅ 결과: {result}")
        
        # 5. 상태 확인
        print("\n5️⃣ 최종 상태")
        status = executor.get_status()
        print(f"   📊 State: {status.get('OperationalState')}")
        
        # 6. 정리
        Path("simple_test_aas.json").unlink(missing_ok=True)
        
        print("\n" + "=" * 60)
        print("🎉 성공!")
        print("=" * 60)
        return True
        
    except Exception as e:
        print(f"\n   ❌ 오류: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = run_simple_test()
    sys.exit(0 if success else 1)
