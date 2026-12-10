#!/usr/bin/env python3
"""Re-encode verified plaintext translations into a *private* F4 staging tree.

Never writes game inputs. Repacked files are NOT installed or approved for
client use. The caller must choose a separate, empty output directory.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

import nzqq_f4_codec as f4
import nzqq_tr as tr
from formats import ini


def digest(data):
    return hashlib.sha256(data).hexdigest()


def durable_write(path,data):
    """Surface delayed writeback failures before reporting a completed package."""
    with path.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def verify_all_originals(source, export, source_manifest):
    ref=source_manifest["files"]
    audit=tr.load(export/"f4-export-audit.json")
    checked=0
    for item in audit["files"]:
        rel=item["path"]
        expected=ref.get(rel)
        original=tr.safe_path(source,rel).read_bytes()
        plain=tr.safe_path(export,rel).read_bytes()
        if (expected is None or expected["format"]!="f4_container"
                or expected["sha256"]!=digest(original)
                or expected["size"]!=len(original)
                or item["export_sha256"]!=digest(plain)
                or f4.decode(original)!=plain or f4.encode(plain)!=original):
            raise ValueError("original F4 roundtrip mismatch: "+rel)
        checked+=1
    return checked


def pack(source_root,export_root,staged_root,ref_file,output_root,verify_all=False,incoming_dir=None):
    source=source_root.resolve()
    export=export_root.resolve()
    staged=staged_root.resolve()
    out=output_root.resolve()
    for protected in (source,export,staged):
        if out.is_relative_to(protected) or protected.is_relative_to(out):
            raise ValueError("output must be separate from all source trees")
    if out.exists() and any(out.iterdir()):
        raise ValueError("output directory must be empty")
    if not (source.is_dir() and export.is_dir() and staged.is_dir()):
        raise ValueError("source, export and staging directories must exist")
    reference=tr.load(ref_file)
    audit=tr.load(export/"f4-export-audit.json")
    exported={row["path"]:row for row in audit["files"]}
    stage_manifest=tr.load(staged/"staged-manifest.json")
    staged_files=stage_manifest["files"]
    room_captions = stage_manifest.get("create_room_captions")
    if room_captions is not None and (room_captions != 1 or reference["version"] != "v155"):
        raise ValueError("unsupported Create Room caption staging version")
    structured_mode=stage_manifest.get("structured_mode")
    if not tr.supported_structured_mode(structured_mode):
        raise ValueError("unsupported structured staging mode")
    if not staged_files:
        raise ValueError("staged-manifest has no changed files")
    verified_all_count=verify_all_originals(source,export,reference) if verify_all else 0
    glossary,bindings=tr.dictionary()
    incoming_entries=None
    if stage_manifest.get("incoming") is not None:
        # Recompute from the same validated inputs as `stage --all`; the staged
        # manifest must match the loaded entries exactly or packing is refused.
        import incoming as incoming_mod
        incoming_entries=incoming_mod.load_all(tr,reference["version"],incoming_dir)
        if not incoming_entries or incoming_mod.summary(incoming_entries)!=stage_manifest["incoming"]:
            raise ValueError("incoming entries do not match staged-manifest")
        bindings=incoming_mod.merge_bindings(bindings,incoming_entries)
    mission_mappings=tr.mission_field_mappings(glossary,structured_mode) if structured_mode else None
    rank_mappings=tr.rank_field_mappings(glossary) if tr.mode_at_least(structured_mode,3) else None
    skill_mappings=tr.skill_field_mappings(glossary,include_pet=tr.mode_at_least(structured_mode,6),extra=tr.mode_at_least(structured_mode,17),latest=tr.mode_at_least(structured_mode,18)) if tr.mode_at_least(structured_mode,4) else None
    talent_mappings=tr.talent_field_mappings(glossary,more=tr.mode_at_least(structured_mode,8),extra=tr.mode_at_least(structured_mode,14)) if tr.mode_at_least(structured_mode,7) else None
    trap_mappings=tr.trap_field_mappings(glossary,more=tr.mode_at_least(structured_mode,10),extra=tr.mode_at_least(structured_mode,15)) if tr.mode_at_least(structured_mode,9) else None
    trap_names=tr.trap_name_mappings(glossary,extra=tr.mode_at_least(structured_mode,15)) if tr.mode_at_least(structured_mode,10) else None
    season_mappings=tr.season_field_mappings(glossary,more=tr.mode_at_least(structured_mode,13)) if tr.mode_at_least(structured_mode,12) else None
    next_commodity_map=tr.next_commodity_description_mappings(glossary) if tr.mode_at_least(structured_mode,63) else None
    legacy_commodity_map=tr.legacy_commodity_description_mappings(glossary) if tr.mode_at_least(structured_mode,64) else None
    further_commodity_map=tr.further_commodity_description_mappings(glossary) if tr.mode_at_least(structured_mode,65) else None
    checked_commodity_map=tr.checked_commodity_description_mappings(glossary) if tr.mode_at_least(structured_mode,66) else None
    extra_review_commodity_map=tr.extra_review_commodity_description_mappings(glossary) if tr.mode_at_least(structured_mode,67) else None
    final_review_commodity_map=tr.final_review_commodity_description_mappings(glossary) if tr.mode_at_least(structured_mode,68) else None
    context_review_commodity_map=tr.context_review_commodity_description_mappings(glossary) if tr.mode_at_least(structured_mode,69) else None
    consistent_review_commodity_map=tr.consistent_review_commodity_description_mappings(glossary) if tr.mode_at_least(structured_mode,70) else None
    refined_review_commodity_map=tr.refined_review_commodity_description_mappings(glossary) if tr.mode_at_least(structured_mode,71) else None
    format_review_commodity_map=tr.format_review_commodity_description_mappings(glossary) if tr.mode_at_least(structured_mode,72) else None
    restored_review_commodity_map=tr.restored_review_commodity_description_mappings(glossary) if tr.mode_at_least(structured_mode,73) else None
    complete_review_commodity_map=tr.complete_review_commodity_description_mappings(glossary) if tr.mode_at_least(structured_mode,74) else None
    skin_extra_mappings=tr.extra_skin_mappings(glossary,final=tr.mode_at_least(structured_mode,77)) if tr.mode_at_least(structured_mode,76) else None
    acquisition_map=tr.commodity_acquisition_mappings(glossary,additional=tr.mode_at_least(structured_mode,79),further=tr.mode_at_least(structured_mode,80),final=tr.mode_at_least(structured_mode,81)) if tr.mode_at_least(structured_mode,78) else None
    season_entry_map=tr.season_entry_mappings(additional=tr.mode_at_least(structured_mode,83)) if tr.mode_at_least(structured_mode,82) else None
    collection_hint_map=tr.collection_hint_mappings(glossary) if tr.mode_at_least(structured_mode,84) else None
    fragment_hint_map=tr.fragment_hint_mappings() if tr.mode_at_least(structured_mode,85) else None
    mecha_chip_map=tr.mecha_chip_mappings(additional=tr.mode_at_least(structured_mode,87), latest=tr.mode_at_least(structured_mode,153)) if tr.mode_at_least(structured_mode,86) else None
    mecha_chip_stats_map=tr.mecha_chip_stats_mappings(additional=tr.mode_at_least(structured_mode,89)) if tr.mode_at_least(structured_mode,88) else None
    season_book_map=tr.season_book_mappings() if tr.mode_at_least(structured_mode,91) else None
    season_book_name_map=tr.season_book_name_mappings() if tr.mode_at_least(structured_mode,92) else None
    mecha_word_label_map=tr.mecha_word_labels_mappings() if tr.mode_at_least(structured_mode,93) else None
    mecha_word_description_map=tr.mecha_word_descriptions_mappings() if tr.mode_at_least(structured_mode,94) else None
    tactics_description_map=tr.tactics_description_mappings() if tr.mode_at_least(structured_mode,95) else None
    tactics_name_map=tr.tactics_name_mappings() if tr.mode_at_least(structured_mode,96) else None
    shop_suit_map=tr.shop_suit_mappings(glossary,additional=tr.mode_at_least(structured_mode,98)) if tr.mode_at_least(structured_mode,97) else None
    endless_grow_map=tr.endless_grow_mappings() if tr.mode_at_least(structured_mode,99) else None
    weapon_damage_map=tr.weapon_damage_mappings() if tr.mode_at_least(structured_mode,100) else None
    legend_source_map=tr.legend_source_mappings() if tr.mode_at_least(structured_mode,101) else None
    legend_extra_name_map=tr.legend_extra_name_mappings(glossary) if tr.mode_at_least(structured_mode,102) else None
    legend_suit_map=tr.legend_suit_mappings(additional=tr.mode_at_least(structured_mode,104),further=tr.mode_at_least(structured_mode,105),latest=tr.mode_at_least(structured_mode,106),final=tr.mode_at_least(structured_mode,107)) if tr.mode_at_least(structured_mode,103) else None
    legend_suit_name_map=tr.legend_suit_name_mappings() if tr.mode_at_least(structured_mode,108) else None
    talent_name_map=tr.talent_name_mappings(glossary) if tr.mode_at_least(structured_mode,109) else None
    pet_skill_name_map=tr.pet_skill_name_mappings(glossary) if tr.mode_at_least(structured_mode,110) else None
    favor_level_map=tr.favor_level_mappings() if tr.mode_at_least(structured_mode,111) else None
    favor_reward_description_map=tr.favor_reward_description_mappings() if tr.mode_at_least(structured_mode,112) else None
    season_store_name_map=tr.season_store_name_mappings() if tr.mode_at_least(structured_mode,113) else None
    context_term_map=tr.context_term_mappings() if tr.mode_at_least(structured_mode,114) else None
    final_skill_description_map=tr.final_skill_description_mappings() if tr.mode_at_least(structured_mode,115) else None
    abyss_element_map=tr.abyss_element_mappings() if tr.mode_at_least(structured_mode,116) else None
    epic_collection_map=tr.epic_collection_mappings(additional=tr.mode_at_least(structured_mode,118)) if tr.mode_at_least(structured_mode,117) else None
    epic_collection_header_map=tr.epic_collection_header_mappings() if tr.mode_at_least(structured_mode,119) else None
    cosmetic_label_map=tr.cosmetic_label_mappings() if tr.mode_at_least(structured_mode,120) else None
    boss_chest_map=tr.boss_chest_mappings(tr.mode_at_least(structured_mode,122),tr.mode_at_least(structured_mode,123),tr.mode_at_least(structured_mode,124)) if tr.mode_at_least(structured_mode,121) else None
    key_binding_map=tr.key_binding_mappings() if tr.mode_at_least(structured_mode,125) else None
    skill_name_map=tr.skill_name_mappings() if tr.mode_at_least(structured_mode,126) else None
    storage_map=tr.storage_mappings(tr.mode_at_least(structured_mode,128)) if tr.mode_at_least(structured_mode,127) else None
    rank_name_map=tr.rank_name_mappings() if tr.mode_at_least(structured_mode,129) else None
    upgrade_dialog_map=tr.upgrade_dialog_mappings() if tr.mode_at_least(structured_mode,130) else None
    suit_item_name_map=tr.suit_item_name_mappings(tr.mode_at_least(structured_mode,132)) if tr.mode_at_least(structured_mode,131) else None
    upgrade_item_name_map=tr.upgrade_item_name_mappings() if tr.mode_at_least(structured_mode,133) else None
    first_win_name_map=tr.first_win_name_mappings(tr.mode_at_least(structured_mode,135),tr.mode_at_least(structured_mode,141)) if tr.mode_at_least(structured_mode,134) else None
    fragment_reward_name_map=tr.fragment_reward_name_mappings() if tr.mode_at_least(structured_mode,136) else None
    upgrade_path_map=tr.upgrade_path_mappings(tr.mode_at_least(structured_mode,138)) if tr.mode_at_least(structured_mode,137) else None
    first_win_label_map=tr.first_win_label_mappings(tr.mode_at_least(structured_mode,140)) if tr.mode_at_least(structured_mode,139) else None
    battle_pass_task_map=tr.battle_pass_task_mappings() if tr.mode_at_least(structured_mode,142) else None
    season_talent_map=tr.season_talent_mappings(tr.mode_at_least(structured_mode,144)) if tr.mode_at_least(structured_mode,143) else None
    weapon_card_map=tr.weapon_card_mappings() if tr.mode_at_least(structured_mode,145) else None
    weapon_label_map=tr.weapon_label_mappings() if tr.mode_at_least(structured_mode,146) else None
    emote_map=tr.emote_mappings() if tr.mode_at_least(structured_mode,147) else None
    abyss_boss_name_map=tr.abyss_boss_name_mappings() if tr.mode_at_least(structured_mode,148) else None
    help_label_map=tr.help_label_mappings() if tr.mode_at_least(structured_mode,149) else None
    heaven_reward_map=tr.heaven_reward_mappings() if tr.mode_at_least(structured_mode,150) else None
    shop_category_map=tr.shop_category_mappings() if tr.mode_at_least(structured_mode,151) else None
    weapon_handbook_map=tr.weapon_handbook_mappings() if tr.mode_at_least(structured_mode,152) else None
    reviewed_commodity_map=tr.reviewed_commodity_description_mappings(glossary) if tr.mode_at_least(structured_mode,62) else None
    context_commodity_names_map=tr.context_commodity_name_mappings(glossary) if tr.mode_at_least(structured_mode,61) else None
    latest_commodity_names_map=tr.latest_commodity_name_mappings(glossary) if tr.mode_at_least(structured_mode,60) else None
    extra_commodity_names_map=tr.extra_commodity_name_mappings(glossary) if tr.mode_at_least(structured_mode,59) else None
    extra_commodity_map=tr.extra_commodity_description_mappings(glossary) if tr.mode_at_least(structured_mode,58) else None
    more_commodity_name_map=tr.more_commodity_name_mappings(glossary) if tr.mode_at_least(structured_mode,57) else None
    next_store=tr.next_store_mappings(glossary) if tr.mode_at_least(structured_mode,53) else None
    latest_store=tr.latest_store_mappings(glossary) if tr.mode_at_least(structured_mode,52) else None
    extra_store=tr.extra_store_mappings(glossary) if tr.mode_at_least(structured_mode,51) else None
    more_store=tr.more_store_mappings(glossary) if tr.mode_at_least(structured_mode,50) else None
    more_core=tr.more_core_mappings(glossary) if tr.mode_at_least(structured_mode,49) else None
    guard_skills=tr.guard_skill_mappings(glossary) if tr.mode_at_least(structured_mode,48) else None
    more_commodity=tr.more_commodity_mappings(glossary) if tr.mode_at_least(structured_mode,47) else None
    hero_skill_map=tr.hero_skill_mappings(glossary) if tr.mode_at_least(structured_mode,46) else None
    favor_mappings=tr.favor_reward_mappings(glossary) if tr.mode_at_least(structured_mode,45) else None
    pet_skill_map=tr.pet_skill_field_mappings(glossary) if tr.mode_at_least(structured_mode,44) else None
    ranked_core=tr.ranked_core_mappings(glossary) if tr.mode_at_least(structured_mode,43) else None
    commodity_name_map=tr.commodity_name_mappings(glossary) if tr.mode_at_least(structured_mode,42) else None
    label_mappings=tr.item_label_mappings(glossary) if tr.mode_at_least(structured_mode,41) else None
    commodity_mappings=tr.commodity_field_mappings(glossary) if tr.mode_at_least(structured_mode,40) else None
    store_mappings=tr.season_store_mappings(glossary) if tr.mode_at_least(structured_mode,39) else None
    card_mappings=tr.card_field_mappings(glossary) if tr.mode_at_least(structured_mode,38) else None
    rouge_mappings=tr.rouge_field_mappings(glossary) if tr.mode_at_least(structured_mode,32) else None
    reward_mappings=tr.reward_field_mappings(glossary) if tr.mode_at_least(structured_mode,29) else None
    item_mappings=tr.item_field_mappings(glossary,more=tr.mode_at_least(structured_mode,20),context=tr.mode_at_least(structured_mode,21),extra=tr.mode_at_least(structured_mode,22),latest=tr.mode_at_least(structured_mode,23),next_batch=tr.mode_at_least(structured_mode,24),next_names=tr.mode_at_least(structured_mode,25),more_names=tr.mode_at_least(structured_mode,26),more_descriptions=tr.mode_at_least(structured_mode,27),latest_descriptions=tr.mode_at_least(structured_mode,28),extra_descriptions=tr.mode_at_least(structured_mode,30),final_descriptions=tr.mode_at_least(structured_mode,31),additional_descriptions=tr.mode_at_least(structured_mode,33),later_descriptions=tr.mode_at_least(structured_mode,34),next_descriptions=tr.mode_at_least(structured_mode,35),supplemental_descriptions=tr.mode_at_least(structured_mode,36),further_descriptions=tr.mode_at_least(structured_mode,37),more_item_batch=tr.mode_at_least(structured_mode,54),context_descriptions=tr.mode_at_least(structured_mode,55),latest_item_names=tr.mode_at_least(structured_mode,56)) if tr.mode_at_least(structured_mode,19) else None
    output={}
    payloads={}
    for rel,row in sorted(staged_files.items()):
        original=tr.safe_path(source,rel).read_bytes()
        plain=tr.safe_path(export,rel).read_bytes()
        translated=tr.safe_path(staged,rel).read_bytes()
        original_info=reference["files"].get(rel)
        exported_info=exported.get(rel)
        if not original_info or original_info["format"]!="f4_container" or not exported_info:
            raise ValueError("unsupported F4 source: "+rel)
        if original_info["sha256"]!=digest(original) or original_info["size"]!=len(original):
            raise ValueError("original changed: "+rel)
        if (exported_info["source_sha256"]!=digest(original)
                or exported_info["export_sha256"]!=digest(plain)
                or row["source_sha256"]!=digest(plain)
                or row["staged_sha256"]!=digest(translated)):
            raise ValueError("source/export/staging hash mismatch: "+rel)
        if f4.decode(original)!=plain or f4.encode(plain)!=original:
            raise ValueError("original F4 did not roundtrip exactly: "+rel)
        text,enc,bom=ini.decode(plain)
        expected,simple,structured=tr.staged_translation(rel,text,glossary,bindings,mission_mappings,rank_mappings,skill_mappings,tr.mode_at_least(structured_mode,6),talent_mappings,trap_mappings,trap_names,season_mappings,item_mappings,reward_mappings,rouge_mappings,card_mappings,store_mappings,commodity_mappings,label_mappings,commodity_name_map,ranked_core,pet_skill_map,favor_mappings,hero_skill_map,more_commodity,guard_skills,more_core,more_store,extra_store,latest_store,next_store,more_commodity_name_map,extra_commodity_map,extra_commodity_names_map,latest_commodity_names_map,context_commodity_names_map,reviewed_commodity_map,next_commodity_map,legacy_commodity_map,further_commodity_map,checked_commodity_map,extra_review_commodity_map,final_review_commodity_map,context_review_commodity_map,consistent_review_commodity_map,refined_review_commodity_map,format_review_commodity_map,restored_review_commodity_map,complete_review_commodity_map,tr.mode_at_least(structured_mode,75),skin_extra_mappings,acquisition_map,season_entry_map,collection_hint_map,fragment_hint_map,mecha_chip_map,mecha_chip_stats_map,tr.mode_at_least(structured_mode,90),season_book_map,season_book_name_map,mecha_word_label_map,mecha_word_description_map,tactics_description_map,tactics_name_map,shop_suit_map,endless_grow_map,weapon_damage_map,legend_source_map,legend_extra_name_map,legend_suit_map,legend_suit_name_map,talent_name_map,pet_skill_name_map,favor_level_map,favor_reward_description_map,season_store_name_map,context_term_map,final_skill_description_map,abyss_element_map,epic_collection_map,epic_collection_header_map,cosmetic_label_map,boss_chest_map,key_binding_map,skill_name_map,storage_map,rank_name_map,upgrade_dialog_map,suit_item_name_map,upgrade_item_name_map,first_win_name_map,fragment_reward_name_map,upgrade_path_map,first_win_label_map,battle_pass_task_map,season_talent_map,weapon_card_map,weapon_label_map,emote_map,abyss_boss_name_map,help_label_map,heaven_reward_map,shop_category_map,weapon_handbook_map)
        if incoming_entries:
            expected,extra=incoming_mod.apply_fields(rel,expected,incoming_entries)
            structured+=extra
        if room_captions:
            from formats import create_room
            expected, extra = create_room.replace(rel, expected)
            structured += extra
        n=simple+structured
        if structured_mode and (row.get("simple_changes")!=simple or
                                row.get("structured_changes")!=structured):
            raise ValueError("staged change category mismatch: "+rel)
        if n!=row["changes"] or translated!=bom+expected.encode(enc):
            raise ValueError("staged change not reproducible from glossary: "+rel)
        if n<=0:
            raise ValueError("no reviewed replacements in staged resource: "+rel)
        packed=f4.encode(translated)
        if f4.decode(packed)!=translated:
            raise ValueError("repacked F4 cannot be recovered: "+rel)
        payloads[rel]=packed
        output[rel]={
            "original_f4_sha256":digest(original),
            "original_plaintext_sha256":digest(plain),
            "reviewed_plaintext_sha256":digest(translated),
            "private_f4_sha256":digest(packed),
            "private_f4_bytes":len(packed),
            "reviewed_replacements":n
        }
        if structured_mode:
            output[rel].update(simple_replacements=simple,structured_replacements=structured)
    out.mkdir(parents=True,exist_ok=True)
    for rel,data in payloads.items():
        path=tr.safe_path(out,rel)
        path.parent.mkdir(parents=True,exist_ok=True)
        durable_write(path,data)
        if digest(path.read_bytes())!=output[rel]["private_f4_sha256"]:
            raise ValueError("private F4 output verification failed: "+rel)
    manifest={
        "schema":1,"version":reference["version"],
        "status":"PRIVATE_STAGING_ONLY_NOT_INSTALLED",
        "original_roundtrips_verified":verified_all_count,
        "files":output
    }
    if structured_mode:
        manifest["structured_mode"]=structured_mode
        manifest["structured_mapping_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch13.json")
        if tr.mode_at_least(structured_mode,3,include_mission_v2=True):
            manifest["structured_mapping_batch16_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch16.json")
        if tr.mode_at_least(structured_mode,3):
            manifest["structured_mapping_batch18_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch18.json")
        if tr.mode_at_least(structured_mode,4):
            manifest["structured_mapping_batch28_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch28.json")
        if tr.mode_at_least(structured_mode,5):
            manifest["structured_mapping_batch30_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch30.json")
        if tr.mode_at_least(structured_mode,6):
            manifest["structured_mapping_batch33_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch33.json")
        if tr.mode_at_least(structured_mode,7):
            manifest["structured_mapping_batch49_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch49.json")
        if tr.mode_at_least(structured_mode,8):
            manifest["structured_mapping_batch50_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch50.json")
        if tr.mode_at_least(structured_mode,9):
            manifest["structured_mapping_batch51_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch51.json")
        if tr.mode_at_least(structured_mode,10):
            manifest["structured_mapping_batch52_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch52_descriptions.json")
            manifest["structured_mapping_batch52_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch52_names.json")
        if tr.mode_at_least(structured_mode,11):
            manifest["structured_mapping_batch53_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch53.json")
        if tr.mode_at_least(structured_mode,12):
            manifest["structured_mapping_batch54_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch54.json")
        if tr.mode_at_least(structured_mode,13):
            manifest["structured_mapping_batch55_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch55.json")
        if tr.mode_at_least(structured_mode,14):
            manifest["structured_mapping_batch56_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch56.json")
        if tr.mode_at_least(structured_mode,15):
            manifest["structured_mapping_batch57_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch57_descriptions.json")
            manifest["structured_mapping_batch57_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch57_names.json")
        if tr.mode_at_least(structured_mode,16):
            manifest["structured_mapping_batch58_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch58.json")
        if tr.mode_at_least(structured_mode,17):
            manifest["structured_mapping_batch59_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch59.json")
        if tr.mode_at_least(structured_mode,18):
            manifest["structured_mapping_batch60_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch60.json")
        if tr.mode_at_least(structured_mode,19):
            manifest["structured_mapping_batch61_item_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch61_item_names.json")
            manifest["structured_mapping_batch61_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch61_item_descriptions.json")
        if tr.mode_at_least(structured_mode,20):
            manifest["structured_mapping_batch62_item_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch62_item_names.json")
        if tr.mode_at_least(structured_mode,21):
            manifest["structured_mapping_batch63_item_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch63_item_names.json")
            manifest["item_context_archive_sha256"]=tr.filehash(tr.ROOT/"archive/v154/item-name-glossary-v72.json")
        if tr.mode_at_least(structured_mode,22):
            manifest["structured_mapping_batch64_item_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch64_item_names.json")
            manifest["structured_mapping_batch64_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch64_item_descriptions.json")
        if tr.mode_at_least(structured_mode,23):
            manifest["structured_mapping_batch65_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch65_item_descriptions.json")
        if tr.mode_at_least(structured_mode,24):
            manifest["structured_mapping_batch66_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch66_item_descriptions.json")
        if tr.mode_at_least(structured_mode,25):
            manifest["structured_mapping_batch67_item_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch67_item_names.json")
        if tr.mode_at_least(structured_mode,26):
            manifest["structured_mapping_batch68_item_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch68_item_names.json")
        if tr.mode_at_least(structured_mode,27):
            manifest["structured_mapping_batch69_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch69_item_descriptions.json")
        if tr.mode_at_least(structured_mode,28):
            manifest["structured_mapping_batch70_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch70_item_descriptions.json")
        if tr.mode_at_least(structured_mode,29):
            manifest["structured_mapping_batch71_rank_rewards_sha256"]=tr.filehash(tr.ROOT/"glossary/v155-localization-reviewed-batch71.json")
        if tr.mode_at_least(structured_mode,30):
            manifest["structured_mapping_batch73_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch73_item_descriptions.json")
        if tr.mode_at_least(structured_mode,31):
            manifest["structured_mapping_batch74_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch74_item_descriptions.json")
        if tr.mode_at_least(structured_mode,32):
            manifest["structured_mapping_batch76_shield_help_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_rouge_manual_batch76.json")
        if tr.mode_at_least(structured_mode,33):
            manifest["structured_mapping_batch77_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch77_item_descriptions.json")
        if tr.mode_at_least(structured_mode,34):
            manifest["structured_mapping_batch78_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch78_item_descriptions.json")
        if tr.mode_at_least(structured_mode,35):
            manifest["structured_mapping_batch79_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch79_item_descriptions.json")
        if tr.mode_at_least(structured_mode,36):
            manifest["structured_mapping_batch80_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch80_item_descriptions.json")
        if tr.mode_at_least(structured_mode,37):
            manifest["structured_mapping_batch81_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch81_item_descriptions.json")
        if tr.mode_at_least(structured_mode,38):
            manifest["structured_mapping_batch82_cards_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_cards_manual_batch82.json")
        if tr.mode_at_least(structured_mode,39):
            manifest["structured_mapping_batch83_store_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_season_store_manual_batch83.json")
        if tr.mode_at_least(structured_mode,40):
            manifest["structured_mapping_batch84_commodity_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_descriptions_batch84.json")
        if tr.mode_at_least(structured_mode,41):
            manifest["structured_mapping_batch85_item_labels_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_item_labels_batch85.json")
        if tr.mode_at_least(structured_mode,42):
            manifest["structured_mapping_batch86_commodity_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_names_batch86.json")
        if tr.mode_at_least(structured_mode,43):
            manifest["structured_mapping_batch87_ranked_core_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ranked_core_text_batch87.json")
        if tr.mode_at_least(structured_mode,44):
            manifest["structured_mapping_batch88_pet_skills_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_pet_skills_batch88.json")
        if tr.mode_at_least(structured_mode,45):
            manifest["structured_mapping_batch90_favor_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_favor_rewards_batch90.json")
        if tr.mode_at_least(structured_mode,46):
            manifest["structured_mapping_batch91_hero_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_hero_skills_batch91.json")
        if tr.mode_at_least(structured_mode,47):
            manifest["structured_mapping_batch94_commodity_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_more_descriptions_batch94.json")
        if tr.mode_at_least(structured_mode,48):
            manifest["structured_mapping_batch96_guard_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_guard_skills_batch96.json")
        if tr.mode_at_least(structured_mode,49):
            manifest["structured_mapping_batch97_core_sha256"]=tr.filehash(tr.ROOT/"glossary/v155-core-reviewed-batch97.json")
        if tr.mode_at_least(structured_mode,50):
            manifest["structured_mapping_batch98_store_sha256"]=tr.filehash(tr.ROOT/"glossary/v155-season-reviewed-batch98.json")
        if tr.mode_at_least(structured_mode,51):
            manifest["structured_mapping_batch99_store_sha256"]=tr.filehash(tr.ROOT/"glossary/v155-season-reviewed-batch99.json")
        if tr.mode_at_least(structured_mode,52):
            manifest["structured_mapping_batch100_store_sha256"]=tr.filehash(tr.ROOT/"glossary/v155-season-reviewed-batch100.json")
        if tr.mode_at_least(structured_mode,53):
            manifest["structured_mapping_batch101_store_sha256"]=tr.filehash(tr.ROOT/"glossary/v155-season-reviewed-batch101.json")
        if tr.mode_at_least(structured_mode,54):
            manifest["structured_mapping_batch102_item_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_item_names_batch102.json")
            manifest["structured_mapping_batch102_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_item_descriptions_batch102.json")
        if tr.mode_at_least(structured_mode,55):
            manifest["structured_mapping_batch103_context_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_item_context_descriptions_batch103.json")
        if tr.mode_at_least(structured_mode,56):
            manifest["structured_mapping_batch104_item_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_item_names_batch104.json")
        if tr.mode_at_least(structured_mode,57):
            manifest["structured_mapping_batch105_commodity_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_more_names_batch105.json")
        if tr.mode_at_least(structured_mode,58):
            manifest["structured_mapping_batch106_commodity_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_extra_descriptions_batch106.json")
        if tr.mode_at_least(structured_mode,59):
            manifest["structured_mapping_batch107_commodity_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_extra_names_batch107.json")
        if tr.mode_at_least(structured_mode,60):
            manifest["structured_mapping_batch108_commodity_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_latest_names_batch108.json")
        if tr.mode_at_least(structured_mode,61):
            manifest["structured_mapping_batch109_commodity_context_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_context_names_batch109.json")
        if tr.mode_at_least(structured_mode,62):
            manifest["structured_mapping_batch110_commodity_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_reviewed_descriptions_batch110.json")
        if tr.mode_at_least(structured_mode,63):
            manifest["structured_mapping_batch111_commodity_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_more_reviewed_descriptions_batch111.json")
        if tr.mode_at_least(structured_mode,64):
            manifest["structured_mapping_batch112_commodity_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_legacy_descriptions_batch112.json")
        if tr.mode_at_least(structured_mode,65):
            manifest["structured_mapping_batch113_commodity_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_reviewed_descriptions_batch113.json")
        if tr.mode_at_least(structured_mode,66):
            manifest["structured_mapping_batch114_commodity_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_checked_descriptions_batch114.json")
        if tr.mode_at_least(structured_mode,67):
            manifest["structured_mapping_batch115_commodity_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_checked_descriptions_batch115.json")
        if tr.mode_at_least(structured_mode,68):
            manifest["structured_mapping_batch116_commodity_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_final_descriptions_batch116.json")
        if tr.mode_at_least(structured_mode,69):
            manifest["structured_mapping_batch117_commodity_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_context_descriptions_batch117.json")
        if tr.mode_at_least(structured_mode,70):
            manifest["structured_mapping_batch118_commodity_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_consistent_descriptions_batch118.json")
        if tr.mode_at_least(structured_mode,71):
            manifest["structured_mapping_batch119_commodity_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_refined_descriptions_batch119.json")
        if tr.mode_at_least(structured_mode,72):
            manifest["structured_mapping_batch120_commodity_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_format_descriptions_batch120.json")
        if tr.mode_at_least(structured_mode,73):
            manifest["structured_mapping_batch121_commodity_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_restored_descriptions_batch121.json")
        if tr.mode_at_least(structured_mode,74):
            manifest["structured_mapping_batch122_commodity_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_complete_descriptions_batch122.json")
        if tr.mode_at_least(structured_mode,76):
            manifest["structured_mapping_batch124_skin_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_skin_reviewed_names_batch124.json")
            manifest["structured_mapping_batch124_skin_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_skin_reviewed_descriptions_batch124.json")
        if tr.mode_at_least(structured_mode,77):
            manifest["structured_mapping_batch125_skin_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_skin_final_descriptions_batch125.json")
        if tr.mode_at_least(structured_mode,78):
            manifest["structured_mapping_batch126_acquisition_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_acquisition_batch126.json")
        if tr.mode_at_least(structured_mode,79):
            manifest["structured_mapping_batch127_acquisition_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_acquisition_batch127.json")
        if tr.mode_at_least(structured_mode,80):
            manifest["structured_mapping_batch128_acquisition_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_acquisition_batch128.json")
        if tr.mode_at_least(structured_mode,81):
            manifest["structured_mapping_batch129_acquisition_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_commodity_acquisition_batch129.json")
        if tr.mode_at_least(structured_mode,82):
            manifest["structured_mapping_batch130_season_entry_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_season_entry_descriptions_batch130.json")
        if tr.mode_at_least(structured_mode,83):
            manifest["structured_mapping_batch131_season_entry_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_season_entry_descriptions_batch131.json")
        if tr.mode_at_least(structured_mode,84):
            manifest["structured_mapping_batch132_collection_hints_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_collection_hints_batch132.json")
        if tr.mode_at_least(structured_mode,85):
            manifest["structured_mapping_batch133_fragment_hints_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_fragment_hints_batch133.json")
        if tr.mode_at_least(structured_mode,86):
            manifest["structured_mapping_batch134_mecha_chip_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_mecha_chip_descriptions_batch134.json")
        if tr.mode_at_least(structured_mode,87):
            manifest["structured_mapping_batch135_mecha_chip_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_mecha_chip_descriptions_batch135.json")
        if tr.mode_at_least(structured_mode,153):
            manifest["structured_mapping_batch501_mecha_reconciled_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_mecha_chip_descriptions_batch501_reconciled.json")
        if tr.mode_at_least(structured_mode,88):
            manifest["structured_mapping_batch136_mecha_stats_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_mecha_chip_stats_batch136.json")
        if tr.mode_at_least(structured_mode,89):
            manifest["structured_mapping_batch137_mecha_stats_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_mecha_chip_stats_batch137.json")
        if tr.mode_at_least(structured_mode,91):
            manifest["structured_mapping_batch139_season_book_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_season_book_descriptions_batch139.json")
        if tr.mode_at_least(structured_mode,92):
            manifest["structured_mapping_batch140_season_book_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_season_book_names_batch140.json")
        if tr.mode_at_least(structured_mode,93):
            manifest["structured_mapping_batch141_mecha_word_labels_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_mecha_word_labels_batch141.json")
        if tr.mode_at_least(structured_mode,94):
            manifest["structured_mapping_batch142_mecha_word_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_mecha_word_descriptions_batch142.json")
        if tr.mode_at_least(structured_mode,95):
            manifest["structured_mapping_batch143_tactics_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_tactics_descriptions_batch143.json")
        if tr.mode_at_least(structured_mode,96):
            manifest["structured_mapping_batch144_tactics_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_tactics_names_batch144.json")
        if tr.mode_at_least(structured_mode,97):
            manifest["structured_mapping_batch145_shop_suit_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_shop_suit_descriptions_batch145.json")
        if tr.mode_at_least(structured_mode,98):
            manifest["structured_mapping_batch146_shop_suit_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_shop_suit_descriptions_batch146.json")
        if tr.mode_at_least(structured_mode,99):
            manifest["structured_mapping_batch147_endless_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_endless_grow_names_batch147.json")
            manifest["structured_mapping_batch147_endless_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_endless_grow_descriptions_batch147.json")
        if tr.mode_at_least(structured_mode,100):
            manifest["structured_mapping_batch148_weapon_damage_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_weapon_damage_descriptions_batch148.json")
        if tr.mode_at_least(structured_mode,101):
            manifest["structured_mapping_batch149_legend_sources_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_legend_sources_batch149.json")
        if tr.mode_at_least(structured_mode,102):
            manifest["structured_mapping_batch150_legend_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_legend_names_batch150.json")
        if tr.mode_at_least(structured_mode,103):
            manifest["structured_mapping_batch151_legend_suits_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_legend_suit_attributes_batch151.json")
        if tr.mode_at_least(structured_mode,104):
            manifest["structured_mapping_batch152_legend_suits_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_legend_suit_attributes_batch152.json")
        if tr.mode_at_least(structured_mode,105):
            manifest["structured_mapping_batch153_legend_suits_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_legend_suit_attributes_batch153.json")
        if tr.mode_at_least(structured_mode,106):
            manifest["structured_mapping_batch154_legend_suits_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_legend_suit_attributes_batch154.json")
        if tr.mode_at_least(structured_mode,107):
            manifest["structured_mapping_batch155_legend_suits_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_legend_suit_attributes_batch155.json")
        if tr.mode_at_least(structured_mode,108):
            manifest["structured_mapping_batch156_legend_suit_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_legend_suit_names_batch156.json")
        if tr.mode_at_least(structured_mode,109):
            manifest["structured_mapping_batch157_talent_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_talent_names_batch157.json")
        if tr.mode_at_least(structured_mode,110):
            manifest["structured_mapping_batch158_pet_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_pet_skill_names_batch158.json")
        if tr.mode_at_least(structured_mode,111):
            manifest["structured_mapping_batch159_favor_stages_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_favor_stages_batch159.json")
            manifest["structured_mapping_batch159_favor_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_favor_reward_names_batch159.json")
        if tr.mode_at_least(structured_mode,112):
            manifest["structured_mapping_batch160_favor_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_favor_reward_descriptions_batch160.json")
        if tr.mode_at_least(structured_mode,113):
            manifest["structured_mapping_batch161_season_store_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_season_store_names_batch161.json")
        if tr.mode_at_least(structured_mode,114):
            manifest["structured_mapping_batch162_context_terms_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_context_terms_batch162.json")
        if tr.mode_at_least(structured_mode,115):
            manifest["structured_mapping_batch163_talent_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_talent_descriptions_batch163.json")
            manifest["structured_mapping_batch163_pet_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_pet_skill_descriptions_batch163.json")
        if tr.mode_at_least(structured_mode,116):
            manifest["structured_mapping_batch164_element_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_elemental_names_batch164.json")
            manifest["structured_mapping_batch164_element_effects_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_elemental_effects_batch164.json")
        if tr.mode_at_least(structured_mode,117):
            manifest["structured_mapping_batch165_epic_collection_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_epic_collection_descriptions_batch165.json")
        if tr.mode_at_least(structured_mode,118):
            manifest["structured_mapping_batch166_epic_collection_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_epic_collection_descriptions_batch166.json")
        if tr.mode_at_least(structured_mode,119):
            manifest["structured_mapping_batch167_epic_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_epic_collection_names_batch167.json")
            manifest["structured_mapping_batch167_epic_summaries_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_epic_collection_summaries_batch167.json")
        if tr.mode_at_least(structured_mode,120):
            manifest["structured_mapping_batch168_shop_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_shop_suit_names_batch168.json")
            manifest["structured_mapping_batch168_dye_suits_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_dye_suits_batch168.json")
            manifest["structured_mapping_batch168_dye_parts_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_dye_parts_batch168.json")
        if tr.mode_at_least(structured_mode,121):
            manifest["structured_mapping_batch169_boss_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_boss_names_batch169.json")
            manifest["structured_mapping_batch169_chest_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_chest_names_batch169.json")
        if tr.mode_at_least(structured_mode,122):
            manifest["structured_mapping_batch170_boss_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_boss_names_batch170.json")
            manifest["structured_mapping_batch170_chest_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_chest_names_batch170.json")
        if tr.mode_at_least(structured_mode,123):
            manifest["structured_mapping_batch171_boss_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_boss_names_batch171.json")
            manifest["structured_mapping_batch171_chest_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_chest_names_batch171.json")
        if tr.mode_at_least(structured_mode,124):
            manifest["structured_mapping_batch172_boss_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_boss_names_batch172.json")
            manifest["structured_mapping_batch172_chest_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_chest_names_batch172.json")
        if tr.mode_at_least(structured_mode,125):
            manifest["structured_mapping_batch173_key_bindings_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_key_binding_descriptions_batch173.json")
        if tr.mode_at_least(structured_mode,126):
            manifest["structured_mapping_batch174_skill_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_skill_names_batch174.json")
        if tr.mode_at_least(structured_mode,127):
            manifest["structured_mapping_batch175_storage_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_storage_names_batch175.json")
            manifest["structured_mapping_batch175_storage_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_storage_descriptions_batch175.json")
        if tr.mode_at_least(structured_mode,128):
            manifest["structured_mapping_batch176_storage_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_storage_descriptions_batch176.json")
        if tr.mode_at_least(structured_mode,129):
            manifest["structured_mapping_batch177_rank_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_rank_names_batch177.json")
        if tr.mode_at_least(structured_mode,130):
            manifest["structured_mapping_batch178_upgrade_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_upgrade_names_batch178.json")
            manifest["structured_mapping_batch178_upgrade_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_upgrade_descriptions_batch178.json")
        if tr.mode_at_least(structured_mode,131):
            manifest["structured_mapping_batch179_suit_item_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_suit_item_names_batch179.json")
        if tr.mode_at_least(structured_mode,132):
            manifest["structured_mapping_batch180_suit_item_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_suit_item_names_batch180.json")
        if tr.mode_at_least(structured_mode,133):
            manifest["structured_mapping_batch181_upgrade_item_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_upgrade_item_names_batch181.json")
        if tr.mode_at_least(structured_mode,134):
            manifest["structured_mapping_batch182_first_win_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_first_win_names_batch182.json")
        if tr.mode_at_least(structured_mode,135):
            manifest["structured_mapping_batch183_first_win_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_first_win_names_batch183.json")
        if tr.mode_at_least(structured_mode,136):
            manifest["structured_mapping_batch184_fragment_reward_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_fragment_reward_names_batch184.json")
        if tr.mode_at_least(structured_mode,137):
            manifest["structured_mapping_batch185_upgrade_paths_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_upgrade_paths_batch185.json")
        if tr.mode_at_least(structured_mode,138):
            manifest["structured_mapping_batch186_upgrade_paths_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_upgrade_paths_batch186.json")
        if tr.mode_at_least(structured_mode,139):
            manifest["structured_mapping_batch187_first_win_modes_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_first_win_modes_batch187.json")
            manifest["structured_mapping_batch187_first_win_maps_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_first_win_maps_batch187.json")
        if tr.mode_at_least(structured_mode,140):
            manifest["structured_mapping_batch188_first_win_maps_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_first_win_maps_batch188.json")
        if tr.mode_at_least(structured_mode,141):
            manifest["structured_mapping_batch189_first_win_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_first_win_names_batch189.json")
        if tr.mode_at_least(structured_mode,142):
            manifest["structured_mapping_batch190_battle_pass_tasks_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_battle_pass_tasks_batch190.json")
        if tr.mode_at_least(structured_mode,143):
            manifest["structured_mapping_batch191_season_talent_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_season_talent_names_batch191.json")
            manifest["structured_mapping_batch191_season_talent_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_season_talent_descriptions_batch191.json")
        if tr.mode_at_least(structured_mode,144):
            manifest["structured_mapping_batch192_season_talent_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_season_talent_names_batch192.json")
            manifest["structured_mapping_batch192_season_talent_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_season_talent_descriptions_batch192.json")
        if tr.mode_at_least(structured_mode,145):
            manifest["structured_mapping_batch193_weapon_card_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_weapon_card_names_batch193.json")
            manifest["structured_mapping_batch193_weapon_card_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_weapon_card_descriptions_batch193.json")
        if tr.mode_at_least(structured_mode,146):
            manifest["structured_mapping_batch194_weapon_inherit_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_weapon_labels_inherit_batch194.json")
            manifest["structured_mapping_batch194_weapon_endless_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_weapon_labels_endless_batch194.json")
        if tr.mode_at_least(structured_mode,147):
            manifest["structured_mapping_batch195_emote_groups_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_emote_groups_batch195.json")
            manifest["structured_mapping_batch195_emote_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_emote_names_batch195.json")
        if tr.mode_at_least(structured_mode,148):
            manifest["structured_mapping_batch196_abyss_boss_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_abyss_boss_names_batch196.json")
        if tr.mode_at_least(structured_mode,149):
            manifest["structured_mapping_batch197_help_labels_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_help_labels_batch197.json")
        if tr.mode_at_least(structured_mode,150):
            manifest["structured_mapping_batch198_heaven_rewards_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_heaven_rewards_batch198.json")
        if tr.mode_at_least(structured_mode,151):
            manifest["structured_mapping_batch199_shop_categories_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_shop_categories_batch199.json")
        if tr.mode_at_least(structured_mode,152):
            manifest["structured_mapping_batch200_weapon_handbook_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_weapon_handbook_batch200.json")
    manifest_path=out/"private-f4-manifest.json"
    manifest_bytes=(json.dumps(manifest,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode("utf-8")
    durable_write(manifest_path,manifest_bytes)
    if manifest_path.read_bytes()!=manifest_bytes:
        raise ValueError("private F4 manifest verification failed")
    print(json.dumps({
        "private_f4_files":len(output),
        "reviewed_replacement_occurrences":sum(v["reviewed_replacements"] for v in output.values()),
        "private_f4_bytes":sum(v["private_f4_bytes"] for v in output.values()),
        "verified_original_count":verified_all_count
    }))
    return output


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-root",type=Path,required=True)
    p.add_argument("--export-root",type=Path,required=True)
    p.add_argument("--staged-root",type=Path,required=True)
    p.add_argument("--reference-manifest",type=Path,required=True)
    p.add_argument("--output-root",type=Path,required=True)
    p.add_argument("--verify-all-originals",action="store_true")
    p.add_argument("--incoming-dir",type=Path,help="incoming directory used by stage --all (default translations/<version>/incoming)")
    a=p.parse_args()
    pack(a.source_root,a.export_root,a.staged_root,a.reference_manifest,
         a.output_root,verify_all=a.verify_all_originals,incoming_dir=a.incoming_dir)
    return 0


if __name__=="__main__":
    raise SystemExit(main())
