"""
Unit Tests - AAS Manager 개별 함수 테스트
"""

import unittest
import json
import sys
from pathlib import Path

# 프로젝트 경로 추가
sys.path.insert(0, str(Path(__file__).parent.parent))

from main import create_aas, update_aas
from utils.aas_validator import validate_aas

class TestAASManager(unittest.TestCase):
    
    def setUp(self):
        """테스트 전 준비"""
        self.test_aas = create_aas(
            asset_id="TEST_001",
            asset_type="robot",
            skills=["SkillA", "SkillB"],
            status="Idle"
        )
    
    def test_create_aas_basic(self):
        """AAS 기본 생성 테스트"""
        aas = create_aas(
            asset_id="BASIC_TEST",
            asset_type="robot"
        )
        
        self.assertEqual(aas["idShort"], "BASIC_TEST")
        self.assertEqual(aas["kind"], "Instance")
        self.assertIn("submodelElements", aas)
    
    def test_create_aas_with_skills(self):
        """AAS 스킬 포함 생성 테스트"""
        aas = create_aas(
            asset_id="SKILL_TEST",
            skills=["MoveToPosition", "ExecuteTrajectory"]
        )
        
        skills_collection = next(
            elem for elem in aas["submodelElements"]
            if elem["idShort"] == "Skills"
        )
        
        skill_names = [s["idShort"] for s in skills_collection["value"]]
        self.assertIn("MoveToPosition", skill_names)
        self.assertIn("ExecuteTrajectory", skill_names)
    
    def test_validate_aas_valid(self):
        """유효한 AAS 검증 테스트"""
        aas = create_aas(asset_id="VALID")
        is_valid, errors = validate_aas(aas)
        
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)
    
    def test_validate_aas_invalid(self):
        """유효하지 않은 AAS 검증 테스트"""
        invalid_aas = {"invalid": "data"}
        is_valid, errors = validate_aas(invalid_aas)
        
        self.assertFalse(is_valid)
        self.assertGreater(len(errors), 0)
    
    def test_update_aas_status(self):
        """AAS 상태 업데이트 테스트"""
        aas = create_aas(asset_id="UPDATE_TEST")
        updated = update_aas(aas, {"Status.OperationalState": "Running"})
        
        status_collection = next(
            elem for elem in updated["submodelElements"]
            if elem["idShort"] == "Status"
        )
        
        operational_state = next(
            elem for elem in status_collection["value"]
            if elem["idShort"] == "OperationalState"
        )
        
        self.assertEqual(operational_state["value"], "Running")
    
    def test_update_aas_custom_field(self):
        """AAS 사용자 정의 필드 업데이트 테스트"""
        aas = create_aas(asset_id="CUSTOM_TEST")
        updated = update_aas(aas, {"custom_field": "custom_value"})
        
        self.assertEqual(updated["custom_field"], "custom_value")
    
    def test_skill_existence(self):
        """스킬 존재 확인 테스트"""
        aas = create_aas(
            asset_id="EXIST_TEST",
            skills=["TestSkill"]
        )
        
        skills_collection = next(
            elem for elem in aas["submodelElements"]
            if elem["idShort"] == "Skills"
        )
        
        skill_names = [s["idShort"] for s in skills_collection["value"]]
        self.assertIn("TestSkill", skill_names)
    
    def test_custom_fields(self):
        """사용자 정의 필드 테스트"""
        aas = create_aas(
            asset_id="CUSTOM_FIELD_TEST",
            custom_fields={
                "firmware": "1.0.0",
                "location": "Workstation_A"
            }
        )
        
        self.assertEqual(aas["firmware"], "1.0.0")
        self.assertEqual(aas["location"], "Workstation_A")

class TestAASValidator(unittest.TestCase):
    
    def test_validate_required_fields(self):
        """필수 필드 검증 테스트"""
        # idShort 누락
        invalid1 = {"id": "test", "kind": "Instance"}
        is_valid, errors = validate_aas(invalid1)
        self.assertFalse(is_valid)
        
        # id 누락
        invalid2 = {"idShort": "test", "kind": "Instance"}
        is_valid, errors = validate_aas(invalid2)
        self.assertFalse(is_valid)
        
        # kind 누락
        invalid3 = {"idShort": "test", "id": "test"}
        is_valid, errors = validate_aas(invalid3)
        self.assertFalse(is_valid)
    
    def test_validate_kind_value(self):
        """kind 값 검증 테스트"""
        # 유효한 kind
        valid = {
            "idShort": "test",
            "id": "test",
            "kind": "Instance"
        }
        is_valid, errors = validate_aas(valid)
        self.assertTrue(is_valid)
        
        # 유효한 kind (Model)
        valid2 = {
            "idShort": "test",
            "id": "test",
            "kind": "Model"
        }
        is_valid, errors = validate_aas(valid2)
        self.assertTrue(is_valid)
        
        # 유효하지 않은 kind
        invalid = {
            "idShort": "test",
            "id": "test",
            "kind": "Invalid"
        }
        is_valid, errors = validate_aas(invalid)
        self.assertFalse(is_valid)

def run_tests():
    """테스트 실행"""
    print("=" * 60)
    print("🧪 Unit Tests 실행")
    print("=" * 60)
    
    # unittest 테스트러너 실행
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # 모든 테스트 클래스 추가
    suite.addTests(loader.loadTestsFromTestCase(TestAASManager))
    suite.addTests(loader.loadTestsFromTestCase(TestAASValidator))
    
    # 실행
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print("\n" + "=" * 60)
    if result.wasSuccessful():
        print("✅ 모든 테스트 통과!")
    else:
        print(f"❌ 실패: {len(result.failures)} 실패, {len(result.errors)} 오류")
    print("=" * 60)
    
    return result.wasSuccessful()

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
