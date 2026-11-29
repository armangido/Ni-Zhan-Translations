"""Synthetic tests for opt-in, schema-restricted mission text staging."""
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
import hashlib
import os
import shutil

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import nzqq_tr as tr
import nzqq_f4_codec as codec
import pack_private_f4 as packer
from formats import structured_missions, structured_ranks, structured_skills


RECORD=(
    '.CombatBattleMissonZHDeatilsList=(CBMissionID = 7, '
    'CBMissionZHName = "你好", CBMissionZNDetails = "你好", '
    'CBMissionIconType = 0, IsCBMissionHaveGuid = False, CBMissionGuidType = 0, '
    'IsCBMissionHaveGOTO = True, CBMissionGOTO = ETest, '
    'IsAutoOpenAwardBox = False, CBMItem1Id = 12, CBMItem1Period = -1, '
    'CBMItem1Count = 3)\r\n'
)


class StructuredMissionStageTests(unittest.TestCase):
    def test_talent_description_only_in_exact_observed_schema(self):
        line='TGMassacreTalentList=(nTalentID=1, nGunType=0, nItemID=2, nTalentType=0, nTalentLevel=1, nSubTalentLevel=1, nTalentName="你好", nTalentDescription="你好")\r\n'
        rewrite=getattr(structured_skills,'replace_talent',lambda text,approved:(text,0))
        self.assertEqual(rewrite(line,{'你好':'Hello'}),(line.replace('nTalentDescription="你好"','nTalentDescription="Hello"'),1))
        bad=line.replace('nItemID=2','nItemID=2,Extra=3')
        self.assertEqual(rewrite(bad,{'你好':'Hello'}),(bad,0))
        self.assertEqual(rewrite(line,{'你好':'Bad "quote"'}),(line,0))

    def test_trap_names_require_separate_opt_in(self):
        line='TGATDGrowSystemDataArray=(ToolId=1,ToolName="你好",ToolDescription="再见",GainPath="x",TechnologyPoint=2,UpdateMaxTime=3,QuickFinishCost=0,PiecesId=0)\r\n'
        rewrite=getattr(structured_skills,'replace_trap',lambda text,approved,**kwargs:(text,0))
        self.assertEqual(rewrite(line,{}),(line,0))
        import inspect
        actual=rewrite(line,{},name_approved={'你好':'Hello'}) if 'name_approved' in inspect.signature(rewrite).parameters else rewrite(line,{})
        self.assertEqual(actual,(line.replace('ToolName="你好"','ToolName="Hello"'),1))

    def test_season_task_description_exact_schema(self):
        line='SeasonTaskDescriptionMaps=(TaskID=1,GroupID=2,TaskDescription="你好 value1",GoBtnType=0)\r\n'
        rewrite=getattr(structured_skills,'replace_season_task',lambda text,approved:(text,0))
        self.assertEqual(rewrite(line,{'你好 value1':'Hello value1'}),(line.replace('你好 value1','Hello value1'),1))
        bad=line.replace('GoBtnType=0','GoBtnType=0,Extra=1')
        self.assertEqual(rewrite(bad,{'你好 value1':'Hello value1'}),(bad,0))
        self.assertEqual(rewrite(line,{'你好 value1':'Hello'}),(line,0))
        self.assertEqual(rewrite(line,{'你好 value1':'Hello 1'}),(line,0))

    def test_trap_description_only_in_observed_schemas(self):
        line='TGATDGrowSystemDataArray=(ToolId=1,ToolName="你好",ToolDescription="你好",GainPath="x",TechnologyPoint=2,UpdateMaxTime=3,QuickFinishCost=0,PiecesId=0,ExToolArray=(0,1))\r\n'
        rewrite=getattr(structured_skills,'replace_trap',lambda text,approved:(text,0))
        self.assertEqual(rewrite(line,{'你好':'Hello'}),(line.replace('ToolDescription="你好"','ToolDescription="Hello"'),1))
        ex=line.replace('TGATDGrowSystemDataArray','TGATDGrowSystemDataArrayEx').replace(',ExToolArray=(0,1)','')
        self.assertEqual(rewrite(ex,{'你好':'Hello'}),(ex.replace('ToolDescription="你好"','ToolDescription="Hello"'),1))
        bad=line.replace('PiecesId=0','PiecesId=0,Unexpected=1')
        self.assertEqual(rewrite(bad,{'你好':'Hello'}),(bad,0))
        self.assertEqual(rewrite(line,{'你好':'Bad "quote"'}),(line,0))

    def test_parser_skips_malformed_values_and_unsafe_translations(self):
        cases=[
            RECORD.replace('CBMissionID = 7','CBMissionID = unexpected'),
            RECORD.replace('IsCBMissionHaveGOTO = True','IsCBMissionHaveGOTO = Maybe'),
            RECORD.replace('CBMItem1Count = 3','CBMItem1Count = 3, Unexpected = 1'),
            RECORD.replace('CBMissionID = 7','CBMissionID = 7, CBMissionID = 8'),
            RECORD.replace('CBMissionZHName = "你好"','CBMissionZHName = "你好'),
        ]
        for line in cases:
            with self.subTest(line=line):
                self.assertEqual(structured_missions.replace(line,{"你好":"Hello"}),(line,0))
        self.assertEqual(structured_missions.replace(RECORD,{"你好":'Bad "quote"'}),(RECORD,0))
        self.assertEqual(structured_missions.replace(RECORD,{"你好":"Hello %s"}),(RECORD,0))
        quoted=RECORD.replace('你好','你好, (你好)')
        expected=quoted.replace('你好, (你好)','Hello, (Hello)')
        self.assertEqual(structured_missions.replace(quoted,{'你好, (你好)':'Hello, (Hello)'}),
                         (expected,2))
        marker=RECORD.replace('你好','你好 $Name$')
        self.assertEqual(structured_missions.replace(marker,{'你好 $Name$':'Hello'}),(marker,0))

    def test_opt_in_changes_only_known_fields_and_rejects_unknown_shapes(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td); game=base/"game"; repo=base/"repo"
            (game/"Config").mkdir(parents=True)
            (repo/"glossary").mkdir(parents=True)
            (repo/"overrides").mkdir(parents=True)
            (repo/"glossary/test.json").write_text(json.dumps({"你好":"Hello"}),encoding="utf-8")
            (repo/"overrides/bindings.json").write_text("[]",encoding="utf-8")
            (repo/"overrides/v155_ui_manual_batch13.json").write_text(json.dumps({"你好":"Hello"}),encoding="utf-8")
            (repo/"overrides/v155_ui_manual_batch16.json").write_text(json.dumps({}),encoding="utf-8")
            unknown=RECORD.replace('CBMItem1Count = 3','CBMItem1Count = 3, Unexpected = 1')
            other=RECORD.replace('.CombatBattleMissonZHDeatilsList=','.OtherRecord=')
            text='[UI]\r\n'+RECORD+unknown+other
            original=text.encode('utf-8'); path=game/'Config/DefaultUI.ini'; path.write_bytes(original)
            manifest=tr.scan(game,'v999')
            with patch.object(tr,'ROOT',repo):
                self.assertEqual(tr.stage(game,manifest,base/'default'),0)
                self.assertEqual(tr.stage(game,manifest,base/'selected',mission_fields=True),1)
            actual=(base/'selected/Config/DefaultUI.ini').read_bytes().decode('utf-8')
            self.assertEqual(actual,'[UI]\r\n'+RECORD.replace('"你好"','"Hello"')+unknown+other)
            self.assertEqual(path.read_bytes(),original)
            report=tr.load(base/'selected/staged-manifest.json')
            self.assertEqual(report['files']['Config/DefaultUI.ini']['structured_changes'],2)
            (repo/"overrides/v155_ui_manual_batch13.json").write_text(json.dumps({"你好":"Changed"}),encoding="utf-8")
            with patch.object(tr,'ROOT',repo), self.assertRaisesRegex(ValueError,'stale'):
                tr.stage(game,manifest,base/'stale',mission_fields=True)

    def test_rank_parser_changes_only_name_and_rejects_other_shapes(self):
        line='.RankInfo = (Name="一等兵一级",Exp=360,Node="keep",Skill="keep",Level=2)\r\n'
        approved={'一等兵一级':'Private First Class - Grade One'}
        expected=line.replace('一等兵一级',approved['一等兵一级'])
        self.assertEqual(structured_ranks.replace(line,approved),(expected,1))
        for bad in [line.replace('Exp=360','Exp=no'),line.replace('Level=2','Level=2,Extra=1'),
                    line.replace('.RankInfo','.Other'),line.replace('Node="keep"','Node="broken')]:
            self.assertEqual(structured_ranks.replace(bad,approved),(bad,0))
        self.assertEqual(structured_ranks.replace(line,{'一等兵一级':'bad "quote"'}),(line,0))

    def test_skill_parser_restricts_description_and_rejects_invalid_records(self):
        lines=[
            '.WingsPhagocytosisMap=(HostWingsItemID=1,IconPath="x",WingsItemID=2,Description="你好",DisplayJudgeItemID=0)\r\n',
            '.SwallowAvatarMaps=(HostAvatarItemID=1,IconPath="x",AvatarItemID=2,Description="你好",Param1=0,Param2=0,StrengthenParam1=0,StrengthenParam2=0,MainWeaponItemIDMaps=())\r\n',
            '.SwallowMiniPetMaps=(HostMiniPetItemID=1,IconPath="x",MiniPetItemID=2,Description="你好")\r\n',
        ]
        for line in lines:
            self.assertEqual(structured_skills.replace(line,{'你好':'Hello'}),(line.replace('你好','Hello'),1))
            bad=line.replace('Description="你好"','Description="你好",Unexpected=1')
            self.assertEqual(structured_skills.replace(bad,{'你好':'Hello'}),(bad,0))
            self.assertEqual(structured_skills.replace(line,{'你好':'Bad "quote"'}),(line,0))
        wrong=lines[1].replace('MainWeaponItemIDMaps=()','MainWeaponItemIDMaps=(1)')
        self.assertEqual(structured_skills.replace(wrong,{'你好':'Hello'}),(wrong,0))

    def test_mapping_versions_preserve_old_scope_and_reject_conflicts(self):
        with tempfile.TemporaryDirectory() as td:
            repo=Path(td); (repo/'overrides').mkdir()
            first=repo/'overrides/v155_ui_manual_batch13.json'
            second=repo/'overrides/v155_ui_manual_batch16.json'
            first.write_text(json.dumps({'你好':'Hello'}),encoding='utf-8')
            second.write_text(json.dumps({'再见':'Goodbye'}),encoding='utf-8')
            glossary={'你好':'Hello','再见':'Goodbye'}
            with patch.object(tr,'ROOT',repo):
                self.assertEqual(tr.mission_field_mappings(glossary,'reviewed_mission_fields_v1'),{'你好':'Hello'})
                self.assertEqual(tr.mission_field_mappings(glossary,'reviewed_mission_fields_v2'),glossary)
                second.write_text(json.dumps({'你好':'Different'}),encoding='utf-8')
                with self.assertRaisesRegex(ValueError,'conflicting'):
                    tr.mission_field_mappings(glossary,'reviewed_mission_fields_v2')

    def test_private_packer_reproduces_opt_in_stage_and_rejects_tampering(self):
        if os.name=='nt' or not shutil.which('openssl'):
            self.skipTest('Private packer needs OpenSSL outside Windows')
        with tempfile.TemporaryDirectory() as td:
            base=Path(td); repo=base/'repo'; src=base/'source'; export=base/'export'
            (repo/'glossary').mkdir(parents=True); (repo/'overrides').mkdir()
            (repo/'glossary/test.json').write_text(json.dumps({'你好':'Hello','一等兵一级':'Private First Class - Grade One','再见':'Goodbye','谢谢':'Thanks','你好 value1':'Hello value1','另外':'Another','额外':'Extra','其他':'Other','另一':'Different','新':'New','最后':'Final','样本':'Sample','示例':'Example','终章':'Epilogue','记录':'Record','终结':'Finish','传说':'Legend','下章':'Next Chapter','故事':'Story','技能':'Skill','伙伴':'Companion','新生':'Rebirth','特殊说明':'Special Instructions'}),encoding='utf-8')
            (repo/'glossary/v155-localization-reviewed-batch71.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/bindings.json').write_text('[]',encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch13.json').write_text(json.dumps({'你好':'Hello'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch16.json').write_text(json.dumps({}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch18.json').write_text(json.dumps({'一等兵一级':'Private First Class - Grade One'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch28.json').write_text(json.dumps({'你好':'Hello'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch30.json').write_text(json.dumps({'再见':'Goodbye'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch33.json').write_text(json.dumps({'谢谢':'Thanks'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch49.json').write_text(json.dumps({'你好':'Hello'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch50.json').write_text(json.dumps({'再见':'Goodbye'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch51.json').write_text(json.dumps({'你好':'Hello'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch52_descriptions.json').write_text(json.dumps({'再见':'Goodbye'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch52_names.json').write_text(json.dumps({'你好':'Hello'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch53.json').write_text(json.dumps({'谢谢':'Thanks'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch54.json').write_text(json.dumps({'你好 value1':'Hello value1'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch55.json').write_text(json.dumps({'你好':'Hello'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch56.json').write_text(json.dumps({'谢谢':'Thanks'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch57_descriptions.json').write_text(json.dumps({'谢谢':'Thanks'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch57_names.json').write_text(json.dumps({'再见':'Goodbye'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch58.json').write_text(json.dumps({'另外':'Another'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch59.json').write_text(json.dumps({'另外':'Another'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch60.json').write_text(json.dumps({'额外':'Extra'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch61_item_names.json').write_text(json.dumps({'你好':'Hello'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch61_item_descriptions.json').write_text(json.dumps({'再见':'Goodbye'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch62_item_names.json').write_text(json.dumps({'另外':'Another'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch63_item_names.json').write_text(json.dumps({'额外':'Extra Item'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch64_item_names.json').write_text(json.dumps({'其他':'Other'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch64_item_descriptions.json').write_text(json.dumps({'另一':'Different'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch65_item_descriptions.json').write_text(json.dumps({'新':'New'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch66_item_descriptions.json').write_text(json.dumps({'最后':'Final'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch67_item_names.json').write_text(json.dumps({'样本':'Sample'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch68_item_names.json').write_text(json.dumps({'示例':'Example'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch69_item_descriptions.json').write_text(json.dumps({'终章':'Epilogue'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch70_item_descriptions.json').write_text(json.dumps({'记录':'Record'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch73_item_descriptions.json').write_text(json.dumps({'终结':'Finish'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch74_item_descriptions.json').write_text(json.dumps({'传说':'Legend'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch77_item_descriptions.json').write_text(json.dumps({'下章':'Next Chapter'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch78_item_descriptions.json').write_text(json.dumps({'故事':'Story'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch79_item_descriptions.json').write_text(json.dumps({'技能':'Skill'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch80_item_descriptions.json').write_text(json.dumps({'伙伴':'Companion'}),encoding='utf-8')
            (repo/'overrides/v155_ui_manual_batch81_item_descriptions.json').write_text(json.dumps({'新生':'Rebirth'}),encoding='utf-8')
            (repo/'overrides/v155_cards_manual_batch82.json').write_text(json.dumps({'name':{},'description1':{},'description2':{}}),encoding='utf-8')
            (repo/'overrides/v155_season_store_manual_batch83.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_descriptions_batch84.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_item_labels_batch85.json').write_text(json.dumps({'RecModeDescr':{},'AdditionDescr':{}}),encoding='utf-8')
            (repo/'overrides/v155_commodity_names_batch86.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_ranked_core_text_batch87.json').write_text(json.dumps({'mission':{},'core':{}}),encoding='utf-8')
            (repo/'overrides/v155_pet_skills_batch88.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_favor_rewards_batch90.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_hero_skills_batch91.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_more_descriptions_batch94.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_guard_skills_batch96.json').write_text(json.dumps({'exclusive':{},'skill':{}}),encoding='utf-8')
            (repo/'glossary/v155-core-reviewed-batch97.json').write_text('{}',encoding='utf-8')
            (repo/'glossary/v155-season-reviewed-batch98.json').write_text('{}',encoding='utf-8')
            (repo/'glossary/v155-season-reviewed-batch99.json').write_text('{}',encoding='utf-8')
            (repo/'glossary/v155-season-reviewed-batch100.json').write_text('{}',encoding='utf-8')
            (repo/'glossary/v155-season-reviewed-batch101.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_item_names_batch102.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_item_descriptions_batch102.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_item_context_descriptions_batch103.json').write_text(json.dumps({'特殊说明':{'expected_glossary':'Special Instructions','target':'Special Description'}}),encoding='utf-8')
            (repo/'overrides/v155_item_names_batch104.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_more_names_batch105.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_extra_descriptions_batch106.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_extra_names_batch107.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_latest_names_batch108.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_context_names_batch109.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_reviewed_descriptions_batch110.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_more_reviewed_descriptions_batch111.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_legacy_descriptions_batch112.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_reviewed_descriptions_batch113.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_checked_descriptions_batch114.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_checked_descriptions_batch115.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_final_descriptions_batch116.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_context_descriptions_batch117.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_consistent_descriptions_batch118.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_refined_descriptions_batch119.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_format_descriptions_batch120.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_restored_descriptions_batch121.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_complete_descriptions_batch122.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_skin_reviewed_names_batch124.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_skin_reviewed_descriptions_batch124.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_skin_final_descriptions_batch125.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_acquisition_batch126.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_acquisition_batch127.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_acquisition_batch128.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_commodity_acquisition_batch129.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_season_entry_descriptions_batch130.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_season_entry_descriptions_batch131.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_collection_hints_batch132.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_fragment_hints_batch133.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_mecha_chip_descriptions_batch134.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_mecha_chip_descriptions_batch135.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_mecha_chip_stats_batch136.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_mecha_chip_stats_batch137.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_season_book_descriptions_batch139.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_season_book_names_batch140.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_mecha_word_labels_batch141.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_mecha_word_descriptions_batch142.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_tactics_descriptions_batch143.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_tactics_names_batch144.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_shop_suit_descriptions_batch145.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_shop_suit_descriptions_batch146.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_endless_grow_names_batch147.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_endless_grow_descriptions_batch147.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_weapon_damage_descriptions_batch148.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_legend_sources_batch149.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_legend_names_batch150.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_legend_suit_attributes_batch151.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_legend_suit_attributes_batch152.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_legend_suit_attributes_batch153.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_legend_suit_attributes_batch154.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_legend_suit_attributes_batch155.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_legend_suit_names_batch156.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_talent_names_batch157.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_pet_skill_names_batch158.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_favor_stages_batch159.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_favor_reward_names_batch159.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_favor_reward_descriptions_batch160.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_season_store_names_batch161.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_context_terms_batch162.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_talent_descriptions_batch163.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_pet_skill_descriptions_batch163.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_elemental_names_batch164.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_elemental_effects_batch164.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_epic_collection_descriptions_batch165.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_epic_collection_descriptions_batch166.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_epic_collection_names_batch167.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_epic_collection_summaries_batch167.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_shop_suit_names_batch168.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_dye_suits_batch168.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_dye_parts_batch168.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_boss_names_batch169.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_chest_names_batch169.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_boss_names_batch170.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_chest_names_batch170.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_boss_names_batch171.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_chest_names_batch171.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_boss_names_batch172.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_chest_names_batch172.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_key_binding_descriptions_batch173.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_skill_names_batch174.json').write_text('{}',encoding='utf-8')
            (repo/'overrides/v155_rouge_manual_batch76.json').write_text('{}',encoding='utf-8')
            (repo/'archive/v154').mkdir(parents=True)
            (repo/'archive/v154/item-name-glossary-v72.json').write_text(json.dumps({'names':{'额外':'Extra Item'}}),encoding='utf-8')
            rel='Config/DefaultUI.ini'; rank='.RankInfo=(Name="一等兵一级",Exp=360,Node="x",Skill="y",Level=2)\r\n'; skill='.SwallowMiniPetMaps=(HostMiniPetItemID=1,IconPath="x",MiniPetItemID=2,Description="你好")\r\n'; pet='.SwallowPetMaps=(HostPetItemID=1,IconPath="x",PetItemID=2,Description="谢谢",Param1=0,Param2=0,StrengthenParam1=0,StrengthenParam2=0,MainWeaponItemIDMaps=(1,2))\r\n'; talent='.TGMassacreTalentList=(nTalentID=1,nGunType=0,nItemID=2,nTalentType=0,nTalentLevel=1,nSubTalentLevel=1,nTalentName="你好",nTalentDescription="你好")\r\n'; talent2=talent.replace('nTalentDescription="你好"','nTalentDescription="再见"'); trap='.TGATDGrowSystemDataArrayEx=(ToolId=1,ToolName="你好",ToolDescription="你好",GainPath="x",TechnologyPoint=2,UpdateMaxTime=3,QuickFinishCost=0,PiecesId=0)\r\n'; plain=('[UI]\r\n'+RECORD+RECORD.replace('你好','再见')+RECORD.replace('你好','谢谢')+RECORD.replace('你好','另外')+rank+skill+skill.replace('Description="你好"','Description="另外"')+skill.replace('Description="你好"','Description="额外"')+pet+talent+talent2+talent.replace('nTalentDescription="你好"','nTalentDescription="谢谢"')+trap+trap.replace('ToolName="你好",ToolDescription="你好"','ToolName="再见",ToolDescription="谢谢"')+'.SeasonTaskDescriptionMaps=(TaskID=1,GroupID=2,TaskDescription="你好 value1",GoBtnType=0)\r\n.SeasonTaskDescriptionMaps=(TaskID=2,GroupID=2,TaskDescription="你好",GoBtnType=0)\r\n').encode(); packed=codec.encode(plain)
            for root in (src,export): (root/'Config').mkdir(parents=True)
            (src/rel).write_bytes(packed); (export/rel).write_bytes(plain)
            item_rel='Config/DefaultItemLibrary.ini'
            item_line='ItemDatas=(ItemName="你好",nItemID=1,ResID1=2,ResID2=3,bDefaultItem=true,bDroppable=false,bCanDonate=false,Location=-1,ItemChineseName="你好",Description="再见",bHasUniqueness=false,bHidden=true)\r\n'
            item_plain=('[Items]\r\n'+item_line+item_line.replace('ItemChineseName="你好"','ItemChineseName="另外"')+item_line.replace('ItemChineseName="你好"','ItemChineseName="额外"')+item_line.replace('ItemChineseName="你好",Description="再见"','ItemChineseName="其他",Description="另一"')+item_line.replace('Description="再见"','Description="新"')+item_line.replace('Description="再见"','Description="最后"')+item_line.replace('ItemChineseName="你好"','ItemChineseName="样本"')+item_line.replace('ItemChineseName="你好"','ItemChineseName="示例"')+item_line.replace('Description="再见"','Description="终章"')+item_line.replace('Description="再见"','Description="记录"')+item_line.replace('Description="再见"','Description="终结"')+item_line.replace('Description="再见"','Description="传说"')+item_line.replace('Description="再见"','Description="下章"')+item_line.replace('Description="再见"','Description="故事"')+item_line.replace('Description="再见"','Description="技能"')+item_line.replace('Description="再见"','Description="伙伴"')+item_line.replace('Description="再见"','Description="新生"')+item_line.replace('Description="再见"','Description="特殊说明"')).encode()
            item_packed=codec.encode(item_plain)
            (src/item_rel).write_bytes(item_packed); (export/item_rel).write_bytes(item_plain)
            ref=base/'reference.json'; digest=lambda b:hashlib.sha256(b).hexdigest()
            tr.save(ref,{'version':'v999','files':{rel:{'format':'f4_container','sha256':digest(packed),'size':len(packed)},item_rel:{'format':'f4_container','sha256':digest(item_packed),'size':len(item_packed)}}})
            tr.save(export/'f4-export-audit.json',{'files':[{'path':rel,'source_sha256':digest(packed),'export_sha256':digest(plain)},{'path':item_rel,'source_sha256':digest(item_packed),'export_sha256':digest(item_plain)}]})
            manifest=tr.scan(export,'v999')
            with patch.object(tr,'ROOT',repo):
                tr.stage(export,manifest,base/'stage',mission_fields=True)
                packer.pack(src,export,base/'stage',ref,base/'packed',verify_all=True)
                self.assertEqual(codec.decode((base/'packed'/rel).read_bytes()),
                                 (base/'stage'/rel).read_bytes())
                packed_manifest=tr.load(base/'packed/private-f4-manifest.json')
                self.assertEqual(packed_manifest['structured_mode'],'reviewed_mission_fields_v2')
                self.assertEqual(packed_manifest['files'][rel]['structured_replacements'],2)
                tr.stage(export,manifest,base/'rankstage',mission_fields=True,rank_fields=True)
                packer.pack(src,export,base/'rankstage',ref,base/'rankpacked',verify_all=True)
                rank_manifest=tr.load(base/'rankpacked/private-f4-manifest.json')
                self.assertEqual(rank_manifest['structured_mode'],'reviewed_ui_fields_v3')
                self.assertEqual(rank_manifest['files'][rel]['structured_replacements'],3)
                self.assertEqual(codec.decode((base/'rankpacked'/rel).read_bytes()),
                                 (base/'rankstage'/rel).read_bytes())
                tr.stage(export,manifest,base/'skillstage',mission_fields=True,rank_fields=True,skill_fields=True)
                packer.pack(src,export,base/'skillstage',ref,base/'skillpacked',verify_all=True)
                skill_manifest=tr.load(base/'skillpacked/private-f4-manifest.json')
                self.assertEqual(skill_manifest['structured_mode'],'reviewed_ui_fields_v4')
                self.assertEqual(skill_manifest['files'][rel]['structured_replacements'],4)
                self.assertEqual(codec.decode((base/'skillpacked'/rel).read_bytes()),
                                 (base/'skillstage'/rel).read_bytes())
                tr.stage(export,manifest,base/'morestage',mission_fields=True,rank_fields=True,skill_fields=True,more_missions=True)
                packer.pack(src,export,base/'morestage',ref,base/'morepacked',verify_all=True)
                more_manifest=tr.load(base/'morepacked/private-f4-manifest.json')
                self.assertEqual(more_manifest['structured_mode'],'reviewed_ui_fields_v5')
                self.assertEqual(more_manifest['files'][rel]['structured_replacements'],6)
                self.assertEqual(codec.decode((base/'morepacked'/rel).read_bytes()),
                                 (base/'morestage'/rel).read_bytes())
                tr.stage(export,manifest,base/'petstage',mission_fields=True,rank_fields=True,skill_fields=True,more_missions=True,pet_fields=True)
                packer.pack(src,export,base/'petstage',ref,base/'petpacked',verify_all=True)
                pet_manifest=tr.load(base/'petpacked/private-f4-manifest.json')
                self.assertEqual(pet_manifest['structured_mode'],'reviewed_ui_fields_v6')
                self.assertEqual(pet_manifest['files'][rel]['structured_replacements'],7)
                self.assertEqual(codec.decode((base/'petpacked'/rel).read_bytes()),
                                 (base/'petstage'/rel).read_bytes())
                self.assertIn('nTalentDescription="你好"',(base/'petstage'/rel).read_text(encoding='utf-8'))
                tr.stage(export,manifest,base/'talentstage',mission_fields=True,rank_fields=True,skill_fields=True,more_missions=True,pet_fields=True,talent_fields=True)
                packer.pack(src,export,base/'talentstage',ref,base/'talentpacked',verify_all=True)
                talent_manifest=tr.load(base/'talentpacked/private-f4-manifest.json')
                self.assertEqual(talent_manifest['structured_mode'],'reviewed_ui_fields_v7')
                self.assertEqual(talent_manifest['files'][rel]['structured_replacements'],8)
                self.assertEqual(codec.decode((base/'talentpacked'/rel).read_bytes()),(base/'talentstage'/rel).read_bytes())
                self.assertIn('nTalentName="你好",nTalentDescription="Hello"',(base/'talentstage'/rel).read_text(encoding='utf-8'))
                self.assertIn('nTalentDescription="再见"',(base/'talentstage'/rel).read_text(encoding='utf-8'))
                tr.stage(export,manifest,base/'moretalentstage',mission_fields=True,rank_fields=True,skill_fields=True,more_missions=True,pet_fields=True,talent_fields=True,more_talents=True)
                packer.pack(src,export,base/'moretalentstage',ref,base/'moretalentpacked',verify_all=True)
                more_manifest=tr.load(base/'moretalentpacked/private-f4-manifest.json')
                self.assertEqual(more_manifest['structured_mode'],'reviewed_ui_fields_v8')
                self.assertEqual(more_manifest['files'][rel]['structured_replacements'],9)
                self.assertEqual(codec.decode((base/'moretalentpacked'/rel).read_bytes()),(base/'moretalentstage'/rel).read_bytes())
                self.assertIn('nTalentDescription="Goodbye"',(base/'moretalentstage'/rel).read_text(encoding='utf-8'))
                self.assertIn('ToolDescription="你好"',(base/'moretalentstage'/rel).read_text(encoding='utf-8'))
                tr.stage(export,manifest,base/'trapstage',mission_fields=True,rank_fields=True,skill_fields=True,more_missions=True,pet_fields=True,talent_fields=True,more_talents=True,trap_fields=True)
                packer.pack(src,export,base/'trapstage',ref,base/'trappacked',verify_all=True)
                trap_manifest=tr.load(base/'trappacked/private-f4-manifest.json')
                self.assertEqual(trap_manifest['structured_mode'],'reviewed_ui_fields_v9')
                self.assertEqual(trap_manifest['files'][rel]['structured_replacements'],10)
                self.assertEqual(codec.decode((base/'trappacked'/rel).read_bytes()),(base/'trapstage'/rel).read_bytes())
                self.assertIn('ToolName="你好",ToolDescription="Hello"',(base/'trapstage'/rel).read_text(encoding='utf-8'))
                tr.stage(export,manifest,base/'moretrapstage',mission_fields=True,rank_fields=True,skill_fields=True,more_missions=True,pet_fields=True,talent_fields=True,more_talents=True,trap_fields=True,more_traps=True)
                packer.pack(src,export,base/'moretrapstage',ref,base/'moretrappacked',verify_all=True)
                moretrap_manifest=tr.load(base/'moretrappacked/private-f4-manifest.json')
                self.assertEqual(moretrap_manifest['structured_mode'],'reviewed_ui_fields_v10')
                self.assertEqual(moretrap_manifest['files'][rel]['structured_replacements'],11)
                self.assertEqual(codec.decode((base/'moretrappacked'/rel).read_bytes()),(base/'moretrapstage'/rel).read_bytes())
                self.assertIn('ToolName="Hello",ToolDescription="Hello"',(base/'moretrapstage'/rel).read_text(encoding='utf-8'))
                self.assertIn('CBMissionZHName = "谢谢"',(base/'moretrapstage'/rel).read_text(encoding='utf-8'))
                tr.stage(export,manifest,base/'extramissionstage',mission_fields=True,rank_fields=True,skill_fields=True,more_missions=True,pet_fields=True,talent_fields=True,more_talents=True,trap_fields=True,more_traps=True,extra_missions=True)
                packer.pack(src,export,base/'extramissionstage',ref,base/'extramissionpacked',verify_all=True)
                extramission_manifest=tr.load(base/'extramissionpacked/private-f4-manifest.json')
                self.assertEqual(extramission_manifest['structured_mode'],'reviewed_ui_fields_v11')
                self.assertEqual(extramission_manifest['files'][rel]['structured_replacements'],13)
                self.assertEqual(codec.decode((base/'extramissionpacked'/rel).read_bytes()),(base/'extramissionstage'/rel).read_bytes())
                self.assertIn('CBMissionZHName = "Thanks"',(base/'extramissionstage'/rel).read_text(encoding='utf-8'))
                self.assertIn('TaskDescription="你好 value1"',(base/'extramissionstage'/rel).read_text(encoding='utf-8'))
                tr.stage(export,manifest,base/'seasonstage',mission_fields=True,rank_fields=True,skill_fields=True,more_missions=True,pet_fields=True,talent_fields=True,more_talents=True,trap_fields=True,more_traps=True,extra_missions=True,season_fields=True)
                packer.pack(src,export,base/'seasonstage',ref,base/'seasonpacked',verify_all=True)
                season_manifest=tr.load(base/'seasonpacked/private-f4-manifest.json')
                self.assertEqual(season_manifest['structured_mode'],'reviewed_ui_fields_v12')
                self.assertEqual(season_manifest['files'][rel]['structured_replacements'],14)
                self.assertEqual(codec.decode((base/'seasonpacked'/rel).read_bytes()),(base/'seasonstage'/rel).read_bytes())
                self.assertIn('TaskDescription="Hello value1"',(base/'seasonstage'/rel).read_text(encoding='utf-8'))
                self.assertIn('TaskDescription="你好",GoBtnType=0',(base/'seasonstage'/rel).read_text(encoding='utf-8'))
                tr.stage(export,manifest,base/'moreseasonstage',mission_fields=True,rank_fields=True,skill_fields=True,more_missions=True,pet_fields=True,talent_fields=True,more_talents=True,trap_fields=True,more_traps=True,extra_missions=True,season_fields=True,more_season=True)
                packer.pack(src,export,base/'moreseasonstage',ref,base/'moreseasonpacked',verify_all=True)
                moreseason_manifest=tr.load(base/'moreseasonpacked/private-f4-manifest.json')
                self.assertEqual(moreseason_manifest['structured_mode'],'reviewed_ui_fields_v13')
                self.assertEqual(moreseason_manifest['files'][rel]['structured_replacements'],15)
                self.assertEqual(codec.decode((base/'moreseasonpacked'/rel).read_bytes()),(base/'moreseasonstage'/rel).read_bytes())
                self.assertIn('TaskDescription="Hello",GoBtnType=0',(base/'moreseasonstage'/rel).read_text(encoding='utf-8'))
                self.assertIn('nTalentDescription="谢谢"',(base/'moreseasonstage'/rel).read_text(encoding='utf-8'))
                tr.stage(export,manifest,base/'extratalentstage',mission_fields=True,rank_fields=True,skill_fields=True,more_missions=True,pet_fields=True,talent_fields=True,more_talents=True,trap_fields=True,more_traps=True,extra_missions=True,season_fields=True,more_season=True,extra_talents=True)
                packer.pack(src,export,base/'extratalentstage',ref,base/'extratalentpacked',verify_all=True)
                extratalent_manifest=tr.load(base/'extratalentpacked/private-f4-manifest.json')
                self.assertEqual(extratalent_manifest['structured_mode'],'reviewed_ui_fields_v14')
                self.assertEqual(extratalent_manifest['files'][rel]['structured_replacements'],16)
                self.assertEqual(codec.decode((base/'extratalentpacked'/rel).read_bytes()),(base/'extratalentstage'/rel).read_bytes())
                self.assertIn('nTalentDescription="Thanks"',(base/'extratalentstage'/rel).read_text(encoding='utf-8'))
                self.assertIn('ToolName="再见",ToolDescription="谢谢"',(base/'extratalentstage'/rel).read_text(encoding='utf-8'))
                tr.stage(export,manifest,base/'extratrapstage',mission_fields=True,rank_fields=True,skill_fields=True,more_missions=True,pet_fields=True,talent_fields=True,more_talents=True,trap_fields=True,more_traps=True,extra_missions=True,season_fields=True,more_season=True,extra_talents=True,extra_traps=True)
                packer.pack(src,export,base/'extratrapstage',ref,base/'extratrappacked',verify_all=True)
                extratrap_manifest=tr.load(base/'extratrappacked/private-f4-manifest.json')
                self.assertEqual(extratrap_manifest['structured_mode'],'reviewed_ui_fields_v15')
                self.assertEqual(extratrap_manifest['files'][rel]['structured_replacements'],18)
                self.assertEqual(codec.decode((base/'extratrappacked'/rel).read_bytes()),(base/'extratrapstage'/rel).read_bytes())
                self.assertIn('ToolName="Goodbye",ToolDescription="Thanks"',(base/'extratrapstage'/rel).read_text(encoding='utf-8'))
                self.assertIn('CBMissionZHName = "另外"',(base/'extratrapstage'/rel).read_text(encoding='utf-8'))
                tr.stage(export,manifest,base/'latestmissionstage',mission_fields=True,rank_fields=True,skill_fields=True,more_missions=True,pet_fields=True,talent_fields=True,more_talents=True,trap_fields=True,more_traps=True,extra_missions=True,season_fields=True,more_season=True,extra_talents=True,extra_traps=True,latest_missions=True)
                packer.pack(src,export,base/'latestmissionstage',ref,base/'latestmissionpacked',verify_all=True)
                latest_manifest=tr.load(base/'latestmissionpacked/private-f4-manifest.json')
                self.assertEqual(latest_manifest['structured_mode'],'reviewed_ui_fields_v16')
                self.assertEqual(latest_manifest['files'][rel]['structured_replacements'],20)
                self.assertEqual(codec.decode((base/'latestmissionpacked'/rel).read_bytes()),(base/'latestmissionstage'/rel).read_bytes())
                self.assertIn('CBMissionZHName = "Another"',(base/'latestmissionstage'/rel).read_text(encoding='utf-8'))
                self.assertIn('Description="另外"',(base/'latestmissionstage'/rel).read_text(encoding='utf-8'))
                tr.stage(export,manifest,base/'extraskillstage',mission_fields=True,rank_fields=True,skill_fields=True,more_missions=True,pet_fields=True,talent_fields=True,more_talents=True,trap_fields=True,more_traps=True,extra_missions=True,season_fields=True,more_season=True,extra_talents=True,extra_traps=True,latest_missions=True,extra_skills=True)
                packer.pack(src,export,base/'extraskillstage',ref,base/'extraskillpacked',verify_all=True)
                extraskill_manifest=tr.load(base/'extraskillpacked/private-f4-manifest.json')
                self.assertEqual(extraskill_manifest['structured_mode'],'reviewed_ui_fields_v17')
                self.assertEqual(extraskill_manifest['files'][rel]['structured_replacements'],21)
                self.assertEqual(codec.decode((base/'extraskillpacked'/rel).read_bytes()),(base/'extraskillstage'/rel).read_bytes())
                self.assertIn('Description="Another"',(base/'extraskillstage'/rel).read_text(encoding='utf-8'))
                self.assertIn('Description="额外"',(base/'extraskillstage'/rel).read_text(encoding='utf-8'))
                tr.stage(export,manifest,base/'latestskillstage',mission_fields=True,rank_fields=True,skill_fields=True,more_missions=True,pet_fields=True,talent_fields=True,more_talents=True,trap_fields=True,more_traps=True,extra_missions=True,season_fields=True,more_season=True,extra_talents=True,extra_traps=True,latest_missions=True,extra_skills=True,latest_skills=True)
                packer.pack(src,export,base/'latestskillstage',ref,base/'latestskillpacked',verify_all=True)
                latestskill_manifest=tr.load(base/'latestskillpacked/private-f4-manifest.json')
                self.assertEqual(latestskill_manifest['structured_mode'],'reviewed_ui_fields_v18')
                self.assertEqual(latestskill_manifest['files'][rel]['structured_replacements'],22)
                self.assertEqual(codec.decode((base/'latestskillpacked'/rel).read_bytes()),(base/'latestskillstage'/rel).read_bytes())
                self.assertIn('Description="Extra"',(base/'latestskillstage'/rel).read_text(encoding='utf-8'))
                tr.stage(export,manifest,base/'itemstage',mission_fields=True,rank_fields=True,skill_fields=True,more_missions=True,pet_fields=True,talent_fields=True,more_talents=True,trap_fields=True,more_traps=True,extra_missions=True,season_fields=True,more_season=True,extra_talents=True,extra_traps=True,latest_missions=True,extra_skills=True,latest_skills=True,item_fields=True)
                self.assertEqual(tr.load(base/'itemstage/staged-manifest.json')['structured_mode'],'reviewed_ui_fields_v19')
                self.assertIn('ItemChineseName="另外",Description="Goodbye"',(base/'itemstage'/item_rel).read_text(encoding='utf-8'))
                tr.stage(export,manifest,base/'moreitemstage',mission_fields=True,rank_fields=True,skill_fields=True,more_missions=True,pet_fields=True,talent_fields=True,more_talents=True,trap_fields=True,more_traps=True,extra_missions=True,season_fields=True,more_season=True,extra_talents=True,extra_traps=True,latest_missions=True,extra_skills=True,latest_skills=True,item_fields=True,more_items=True)
                self.assertEqual(tr.load(base/'moreitemstage/staged-manifest.json')['structured_mode'],'reviewed_ui_fields_v20')
                self.assertIn('ItemChineseName="额外",Description="Goodbye"',(base/'moreitemstage'/item_rel).read_text(encoding='utf-8'))
                tr.stage(export,manifest,base/'contextitemstage',mission_fields=True,rank_fields=True,skill_fields=True,more_missions=True,pet_fields=True,talent_fields=True,more_talents=True,trap_fields=True,more_traps=True,extra_missions=True,season_fields=True,more_season=True,extra_talents=True,extra_traps=True,latest_missions=True,extra_skills=True,latest_skills=True,item_fields=True,more_items=True,context_items=True)
                self.assertEqual(tr.load(base/'contextitemstage/staged-manifest.json')['structured_mode'],'reviewed_ui_fields_v21')
                self.assertIn('ItemChineseName="其他",Description="另一"',(base/'contextitemstage'/item_rel).read_text(encoding='utf-8'))
                tr.stage(export,manifest,base/'allreviewedstage',all_reviewed=True)
                self.assertEqual((base/'allreviewedstage'/rel).read_bytes(),(base/'latestskillstage'/rel).read_bytes())
                self.assertFalse((base/'latestskillstage'/item_rel).exists())
                item_result=(base/'allreviewedstage'/item_rel).read_text(encoding='utf-8')
                self.assertIn('ItemName="你好"',item_result)
                self.assertIn('ItemChineseName="Hello",Description="Goodbye"',item_result)
                packer.pack(src,export,base/'allreviewedstage',ref,base/'allreviewedpacked',verify_all=True)
                item_manifest=tr.load(base/'allreviewedpacked/private-f4-manifest.json')
                self.assertEqual(item_manifest['structured_mode'],'reviewed_ui_fields_v126')
                self.assertEqual(item_manifest['files'][item_rel]['structured_replacements'],36)
                self.assertIn('ItemChineseName="Another",Description="Goodbye"',item_result)
                self.assertIn('ItemChineseName="Extra Item",Description="Goodbye"',item_result)
                self.assertIn('ItemChineseName="Other",Description="Different"',item_result)
                self.assertIn('ItemChineseName="Hello",Description="New"',item_result)
                self.assertIn('ItemChineseName="Hello",Description="Final"',item_result)
                self.assertIn('ItemChineseName="Sample",Description="Goodbye"',item_result)
                self.assertIn('ItemChineseName="Example",Description="Goodbye"',item_result)
                self.assertIn('ItemChineseName="Hello",Description="Epilogue"',item_result)
                self.assertIn('ItemChineseName="Hello",Description="Record"',item_result)
                self.assertIn('ItemChineseName="Hello",Description="Finish"',item_result)
                self.assertIn('ItemChineseName="Hello",Description="Legend"',item_result)
                self.assertIn('ItemChineseName="Hello",Description="Next Chapter"',item_result)
                self.assertIn('ItemChineseName="Hello",Description="Story"',item_result)
                self.assertIn('ItemChineseName="Hello",Description="Skill"',item_result)
                self.assertIn('ItemChineseName="Hello",Description="Companion"',item_result)
                self.assertIn('ItemChineseName="Hello",Description="Rebirth"',item_result)
                self.assertIn('ItemChineseName="Hello",Description="Special Description"',item_result)
                self.assertEqual(codec.decode((base/'allreviewedpacked'/item_rel).read_bytes()),(base/'allreviewedstage'/item_rel).read_bytes())
                self.assertIn('谢谢',(base/'morestage'/rel).read_text(encoding='utf-8'))
                stage_manifest=tr.load(base/'stage/staged-manifest.json')
                stage_manifest['files'][rel]['structured_changes']=1
                tr.save(base/'stage/staged-manifest.json',stage_manifest)
                with self.assertRaisesRegex(ValueError,'category mismatch'):
                    packer.pack(src,export,base/'stage',ref,base/'tampered')
            self.assertEqual((src/rel).read_bytes(),packed)
            self.assertEqual((export/rel).read_bytes(),plain)


if __name__=='__main__':
    unittest.main()
