"""Tales of Xillia field conversion: decrypted PS3 SAVE (BLUS31006) -> PC SaveData JSON.

convert(save_bytes, param_sfo_path, icon_png_bytes, template_pc_json) -> (pc_json, sfo, leader)

SAVE      decrypted PS3 SAVE (big-endian, 453760 bytes, starts 00 64 00 22)
TEMPLATE  any PC SaveDataN.data from the same Steam account. Used only for
          PC-only blocks (key bindings, BGM unlocks, DLC ownership, config).
"""
import copy, datetime, json, math, struct, sys

BE = '>'

class Blk:
    def __init__(self, data, off, size):
        self.d, self.o, self.n = data, off, size
    def u8(self, a): return self.d[self.o + a]
    def u16(self, a): return struct.unpack_from('>H', self.d, self.o + a)[0]
    def u32(self, a): return struct.unpack_from('>I', self.d, self.o + a)[0]
    def i32(self, a): return struct.unpack_from('>i', self.d, self.o + a)[0]
    def u64(self, a): return struct.unpack_from('>Q', self.d, self.o + a)[0]
    def f32(self, a):
        v = struct.unpack_from('>f', self.d, self.o + a)[0]
        return 0.0 if (math.isnan(v) or math.isinf(v)) else v
    def arr(self, kind, a, n):
        size = {'u8': 1, 'u16': 2, 'u32': 4, 'i32': 4, 'f32': 4}[kind]
        return [getattr(self, kind)(a + i * size) for i in range(n)]
    def s(self, a, n):
        raw = self.d[self.o + a:self.o + a + n]
        return raw.split(b'\0', 1)[0].decode('ascii', 'replace')


def toc(data):
    ver, n, total = struct.unpack_from('>HHI', data, 0)
    assert ver == 100 and total == len(data), 'not a decrypted Xillia PS3 SAVE'
    out = {}
    for i in range(n):
        no, do, sz, _ = struct.unpack_from('>IIII', data, 16 + 16 * i)
        name = data[no:data.index(b'\0', no)].decode()
        if name:
            out[name] = Blk(data, do, sz)
    return out


def char_flags(bytes_, n_pc):
    """PS3 char[] bit array (8 flags per byte, LSB first) -> PC Char[]
    (16 flags per char, LSB first)."""
    out = [0] * n_pc
    for k in range(min(n_pc, (len(bytes_) + 1) // 2)):
        lo = bytes_[2 * k]
        hi = bytes_[2 * k + 1] if 2 * k + 1 < len(bytes_) else 0
        out[k] = lo | (hi << 8)
    return out


def deg(rad):
    return rad * 180.0 / math.pi


def unity_vec(x, y, z):
    # Same as the game's TO11Script.translateVectorUnity: (-x, y, -z) / 100
    return {'x': -x / 100.0, 'y': y / 100.0, 'z': -z / 100.0}


def rtc_tick_hour(tick):
    # CellRtcTick: microseconds since 0001-01-01 00:00 UTC
    try:
        return (datetime.datetime(1, 1, 1) + datetime.timedelta(microseconds=tick)).hour
    except OverflowError:
        return 0

# ---------------------------------------------------------------- blocks

def party_profile(b, tpl):
    j = copy.deepcopy(tpl)
    p = j['mPartyProfileData']
    p['mVersion'] = b.i32(0x00)
    p['mTotalPlayTime'] = b.u64(0x08)
    p['mCurrentPlayTime'] = b.u64(0x10)
    p['mGald'] = b.u32(0x18)
    # PS3 writes 0 for "no current side event"; PC uses -1. Event list 0 is the first
    # main-story event, never a side event. A PC value of 0 makes the field start-up fail:
    # black screen until the menu opens, wrong minimap and world map (user-tested).
    sub = b.i32(0x1c)
    p['mCurrentSubEventListNo'] = -1 if sub <= 0 else sub
    p['mMapStayTime'] = b.u64(0x20)
    p['mOverLimits'] = b.f32(0x28)
    p['mCurrentEventListNo'] = b.i32(0x2c)
    p['mShopBuildPoint'] = b.arr('i32', 0x30, 5)
    p['mShopBuildLevel'] = b.arr('i32', 0x44, 5)
    p['mPrevShopBuildBonusTime'] = rtc_tick_hour(b.u64(0x58))
    p['mShopBuildBonus'] = b.arr('i32', 0x60, 5)
    p['mShopBuildBonusKind'] = b.arr('i32', 0x74, 5)
    p['mBottle'] = b.i32(0x88)
    grade = b.arr('u8', 0x8c, 64)
    p['mGradeShopFlag'] = char_flags(grade, 64)
    p['mOnOffGradeShopFlag'] = char_flags(grade, 64)   # PC-only toggle: all bought = on
    p['mFameFlag'] = char_flags(b.arr('u8', 0xcc, 64), 64)
    p['mGameClearCountJUR'] = b.u32(0x10c)
    p['mOverLimitsCondition'] = b.i32(0x110)
    p['mActiveCookItemId'] = b.i32(0x114)
    p['mRemainCookBattleCount'] = b.i32(0x118)
    p['mUpdateShopBuildBonusFlag'] = bool(b.u8(0x11c))
    p['mBattleShopBuildBonusJudgePercent'] = b.i32(0x120)
    p['mNextShopBuildBonus'] = b.arr('i32', 0x124, 5)
    p['mNextShopBuildBonusKind'] = b.arr('i32', 0x138, 5)
    p['mAutoItemEnable'] = bool(b.u8(0x14c))
    p['mFameGetRequestFlag'] = char_flags(b.arr('u8', 0x14d, 64), 64)
    p['mEncounterCount'] = b.i32(0x190)
    p['mGameClearCountMIR'] = b.u32(0x194)
    p['mBattleResultFlag'] = b.arr('u32', 0x198, 16)
    p['mBeforeCookItemId'] = b.i32(0x1d8)
    p['mTotalWorldMapJumpCount'] = b.i32(0x1dc)
    p['mDetailWorldMapJumpCount'] = b.i32(0x1e0)
    p['mScenarioEncounterCount'] = [
        {'ScenarioFlag': b.i32(0x1e4 + 8 * i), 'Count': b.i32(0x1e8 + 8 * i)} for i in range(16)]
    p['mBattleResultDialogueCount'] = b.i32(0x264)
    p['mLocationStayTime'] = b.u64(0x268)
    p['mTotalBlackFeatherCount'] = b.i32(0x270)
    e = j['mEventListData']
    op = b.arr('u16', 0x1000, 512)
    e['mOpenBitFlag'] = [op[2 * k] | (op[2 * k + 1] << 16) for k in range(256)]
    e['mOpenBitFlag'] = [v - (1 << 32) if v >= 1 << 31 else v for v in e['mOpenBitFlag']]
    def s32(lst): return [v - (1 << 32) if v >= 1 << 31 else v for v in lst]
    e['mUpdateBitFlag'] = s32(b.arr('u32', 0x1400, 16))
    e['mNewBitFlag'] = s32(b.arr('u32', 0x1440, 16))
    e['mCompleteBitFlag'] = s32(b.arr('u32', 0x1480, 16))
    e['mSynopsisOpenBitFlag'] = s32(b.arr('u32', 0x14c0, 32))
    view = s32(b.arr('u32', 0x1540, 32))
    # PS3 has no view flags: mark every opened event list as already viewed
    if not any(view):
        view = [0] * 32
        for ev in range(512):
            if op[ev]:
                view[ev >> 5] |= 1 << (ev & 31)
        view = s32(view)
    e['mViewBitFlag'] = view
    j['mDefeatHistoryData']['mFlag'] = b.arr('u32', 0x1800, 64)
    return j


def change_map(b, tpl):
    m = b.s(0x00, 32)
    loc = b.s(0x20, 32) or m
    return {'map': m, 'location': loc}


def scenario(b, tpl):
    j = copy.deepcopy(tpl)
    j['map'] = b.s(0x00, 32)
    j['pos'] = unity_vec(b.f32(0x20), b.f32(0x24), b.f32(0x28))
    d = (deg(b.f32(0x2c)) + 180.0 + 180.0) % 360.0 - 180.0
    j['dir'] = d
    j['start'] = unity_vec(b.f32(0x30), b.f32(0x34), b.f32(0x38))
    j['version'] = b.u16(0x3c)
    j['route'] = b.u16(0x3e)
    j['flag'] = b.i32(0x40)
    j['yaw'] = d
    j['globalbuffer']['global'] = script_global(b, j['globalbuffer']['global'])
    j['bitflags'] = b.arr('u8', b.n - 0x200, 512)
    return j


def script_global(b, g):
    """SCRIPT_GLOBAL (map gimmick and side quest state). PS3 offsets are relative to
    the Scenario block; anchors checked against the data: terrain table stride 0x18 at
    0x4b0, black feather counts at 0x818/0x8bc, dig ore count at 0x9d0."""
    g = copy.deepcopy(g)
    # gadget and terrain tables hold PS3 string pointers: reset to PC defaults
    for e in g['aRTMapGadgetCtrl']:
        e['nID'], e['szUniqName'] = 0, ''
    for e in g['aRTMapTerrainCtrl']:
        e.update({'szTerrainName': '', 'szTerrainFile': '', 'x': 0.0, 'y': 0.0, 'z': 0.0, 'nDir': 0})
    def blocks(a, n):
        out = []
        for i in range(n):
            x, y, z = b.f32(a + 16 * i), b.f32(a + 16 * i + 4), b.f32(a + 16 * i + 8)
            v = unity_vec(x, y, z) if (x or y or z) else {'x': 0.0, 'y': 0.0, 'z': 0.0}
            v['nUniqNo'] = b.i32(a + 16 * i + 12)
            out.append(v)
        return out
    def tun(a):
        return {'nFlg': b.u32(a), 'nRockHP': b.arr('i32', a + 4, 32), 'nOreItem': b.arr('i32', a + 0x84, 16)}
    def ore(a):
        return {'nSetNum': b.u16(a), 'aOreData': [{'nTableIndexNo': v} for v in b.arr('u16', a + 2, 10)]}
    g['dummy'] = b.u32(0x80)
    g['nDUN_UND_FLG'] = b.u32(0x184)
    g['aDUN_TUN_001'] = tun(0x188)
    g['aDUN_TUN_002'] = tun(0x24c)
    for i in range(8):
        a = 0x310 + 0x34 * i
        g['aDUN_ARM_%03d' % (10 + i)] = {'aBlock': blocks(a, 3), 'nLiftFloor': b.u32(a + 0x30)}
    g['aDUN_FNL'] = {'nStepOnSwitchGNo': b.u16(0x7b0), 'nStepOnSwitchBNo': b.u16(0x7b2)}
    g['aDUN_CAS'] = {'nElvStartupFloor': b.u16(0x7b4)}
    for k, a in (('015', 0x7b8), ('018', 0x7d8), ('021', 0x7f8)):
        g['aDUN_ELE_' + k] = {'aBlock': blocks(a, 2)}
    g['nSUB_001_0_Wing'] = b.u32(0x818)
    for k, a in (('013', 0x81c), ('023', 0x83c)):
        g['aDUN_HOM_' + k] = {'aBlock': blocks(a, 2)}
    for k, a in (('001', 0x85c), ('002', 0x87c), ('003', 0x89c)):
        g['aDUN_FOR_' + k] = {'aPoisonMushroom': [{'nDisableCount': v} for v in b.arr('u32', a, 8)]}
    g['nSUB_001_0_Wing_Total'] = b.u32(0x8bc)
    g['aDUN_URS'] = {'nStepOnSwitchGNo': b.u16(0x8c0), 'nStepOnSwitchBNo': b.u16(0x8c2),
                     'nGimmickFlg': b.u16(0x8c4)}
    g['aDUN_HOM_SCH'] = {'nShortChatOccurCount': b.u32(0x8c8), 'nShortChatFlg': b.u32(0x8cc)}
    g['aDUN_TUN_001_ORE'] = ore(0x8d0)
    g['aDUN_TUN_002_ORE'] = ore(0x8e6)
    for i, k in enumerate(['bDUN_CAS_000_MC_CTRL_SE', 'bDUN_CAS_009_MC_CTRL_SE', 'bDUN_CAS_010_MC_CTRL_SE',
                           'bDUN_CAS_011_MC_CTRL_SE', 'bTOW_GRG_ELV_CTRL_SE', 'bDUN_ELE_ELV_CTRL_SE',
                           'bIND_MAC_ELV_CTRL_SE']):
        g[k] = bool(b.u8(0x8fc + i))
    g['aDUN_TUN_000'] = tun(0x904)
    for i, k in enumerate(['bBattleEventWaitBoot', 'bDUN_HOM_005_MC_CTRL_SE', 'bDUN_HOM_011_MC_CTRL_SE',
                           'bDUN_HOM_015_MC_CTRL_SE', 'bDUN_HOM_021_MC_CTRL_SE']):
        g[k] = bool(b.u8(0x9c8 + i))
    g['nDUN_TUN_DIG_ORE_NUM'] = b.i32(0x9d0)
    g['bDUN_ARM_ELV_CTRL_SE'] = bool(b.u8(0x9d4))
    g['nFNL_HELP_ORDER'] = b.arr('i32', 0x9d8, 4)
    g['nFNL_007_TRAP_SEED'] = b.i32(0x9e8)
    g['nSNO_000_ROPEWAY_ARRIVAL_SE_FLAG'] = b.i32(0x9ec)
    g['nSNO_002_ROPEWAY_ARRIVAL_SE_FLAG'] = b.i32(0x9f0)
    return g


STATUS_SCALARS = [
    ('partyID', 0x14), ('level', 0x18), ('hp', 0x1c), ('tp', 0x20), ('ac', 0x24),
    ('baseHPMax', 0x30), ('baseTPMax', 0x34), ('baseACMax', 0x38), ('baseSPMax', 0x3c),
    ('baseStrength', 0x40), ('baseIntelligence', 0x44), ('baseStamina', 0x48),
    ('baseDexterity', 0x4c), ('baseAgility', 0x50), ('baseSpirit', 0x54), ('baseLuck', 0x58),
    ('condition', 0x23fc), ('skillRecommendedType', 0x2504), ('partyType', 0x2550),
    ('costume', 0x2554), ('hair', 0x2558), ('totalExp', 0x266c), ('gp', 0x2670),
    ('costumeStack', 0x2714), ('hairStack', 0x2718),
]
STATUS_ARRAYS = [
    ('elementEndurance', 'f32', 0x5c, 6), ('equipment', 'i32', 0x74, 4),
    ('magicArtsLearn', 'u32', 0x84, 64), ('magicArtsEnable', 'u32', 0x184, 64),
    ('magicArtsCount', 'i32', 0x284, 2048), ('skillLearn', 'u32', 0x2284, 32),
    ('skillEnable', 'u32', 0x2304, 32), ('slotMagicArts', 'i32', 0x2384, 8),
    ('slotShortcutUser', 'i32', 0x23a4, 8), ('slotShortcutMagicArts', 'i32', 0x23c4, 8),
    ('conditionTime', 'f32', 0x2400, 32), ('conditionEffect', 'f32', 0x2480, 32),
    ('attachment', 'i32', 0x255c, 3), ('attachmentTransform', 'u32', 0x2660, 3),
    ('counter', 'i32', 0x26a8, 16), ('strategy', 'i32', 0x26e8, 7),
    ('equipmentStack', 'i32', 0x2704, 4), ('attachmentStack', 'i32', 0x271c, 3),
]
RESIDUE = ['HPMax', 'TPMax', 'ACMax', 'SPMax', 'Strength', 'Intelligence', 'Stamina',
           'Dexterity', 'Agility', 'Spirit', 'Luck']
HERB = ['HPMax', 'TPMax', 'SPMax', 'Strength', 'Intelligence', 'Stamina', 'Dexterity',
        'Agility', 'Spirit']


def matrix(b, a):
    v = b.arr('f32', a, 16)
    keys = ['e%d%d' % (r, c) for r in range(4) for c in range(4)]
    return dict(zip(keys, v))


def color(b, a):
    return dict(zip('rgba', b.arr('f32', a, 4)))


def player_status(b, tpl):
    j = copy.deepcopy(tpl)
    ps = j['mPlayerStatusData']
    ps['mVersion'] = b.i32(0)
    st = ps['mStatus']
    st['bParty'] = bool(b.u8(0x10))
    for k, a in STATUS_SCALARS:
        st[k] = b.u32(a) if k in ('condition', 'partyType') else b.i32(a)
    for k, t, a, n in STATUS_ARRAYS:
        st[k] = b.arr(t, a, n)
    st['bTipoEquip'] = bool(b.u8(0x2500))
    st['firstName'] = b.s(0x2510, 0x40)
    st['attachmentMatrix'] = [matrix(b, 0x2570 + 0x40 * i) for i in range(3)]
    st['attachmentColor'] = [color(b, 0x2630 + 0x10 * i) for i in range(3)]
    st['formationIndex'] = {'x': float(b.i32(0x2674)), 'y': float(b.i32(0x2678))}
    for i, k in enumerate(RESIDUE):
        st['baseResidue' + k] = b.f32(0x267c + 4 * i)
    for i, k in enumerate(RESIDUE):
        st['baseCoefficient' + k] = b.i32(0x2728 + 4 * i)
    for i, k in enumerate(HERB):
        st['herb' + k] = b.i32(0x2754 + 4 * i)
    li = j['mLinkInfo']
    li['condition'], li['partner'], li['colorPattern'], li['frame'] = b.arr('i32', 0x6000, 4)
    li['history'] = b.arr('i32', 0x6010, 6)
    g = j['mGrowthStatus']
    g['mNodeFlag'] = b.arr('u8', 0x6400, 128)
    g['mLineFlag'] = b.arr('u8', 0x6480, 128)
    g['mPlaneFlag'] = b.arr('u8', 0x6500, 64)
    g['mOrbLevel'] = b.arr('u32', 0x6540, 4)
    g['mNodeNumFlag'] = b.arr('u32', 0x6550, 4)
    g['mLineNumFlag'] = b.arr('u32', 0x6560, 4)
    g['mPlaneNumFlag'] = b.arr('u32', 0x6570, 4)
    g['mCurrentOrbSheet'] = b.u32(0x6580)
    g['mCurrentNode'] = b.arr('u32', 0x6584, 4)
    g['mNumOrbSheet'] = b.u32(0x6594)
    g['mNumEnableMaxOrbSheet'] = b.u32(0x6598)
    ac = []
    for i in range(8):
        a = 0x6800 + 0x120 * i
        ac.append({'mCostume': b.i32(a), 'mHair': b.i32(a + 4),
                   'mAttachment': b.arr('i32', a + 8, 3),
                   'mAttachmentMatrix': [matrix(b, a + 0x20 + 0x40 * k) for k in range(3)],
                   'mAttachmentColor': [color(b, a + 0xe0 + 0x10 * k) for k in range(3)],
                   'mAttachmentTransform': b.arr('u32', a + 0x110, 3)})
    j['mAttachmentCustomData'] = ac
    n = min(b.u32(0x7c00), 1024)
    j['mGrowthTransferData'] = {'mNodeGettingOrder': b.arr('u16', 0x7400, n)}
    j['mGrowthTransferReferenceData'] = {'mNodeGettingOrder': []}
    return j


def play_record(b, tpl):
    j = copy.deepcopy(tpl)
    j['mVersion'] = b.i32(0)
    j['mPlayRecordData']['mValue'] = b.arr('i32', 4, 1024)
    return j


def player_save(b, tpl):
    j = copy.deepcopy(tpl)
    j['mPlayerData']['mVersion'] = b.i32(0)
    j['mPlayerData']['mOperation'] = b.i32(4)
    # mHoldDush is a PC input preference: keep the PC value
    return j


def map_link(b, tpl):
    return {'visits': b.arr('u32', 0, 32)}


def map_link_list(b, tpl):
    return {'bootcount': b.u32(0)}


def npc_layout(b, tpl):
    return {'talked': b.arr('u32', 0, 512)}


def encount_symbol(b, tpl):
    res = [{'index': b.i32(12 * i), 'count': b.i32(12 * i + 4), 'limit': b.i32(12 * i + 8)}
           for i in range(256)]
    st = []
    for i in range(128):
        a = 0xc00 + 16 * i
        st.append({'index': b.i32(a), 'group': b.i32(a + 4), 'rare': bool(b.u8(a + 8)),
                   'strong': bool(b.u8(a + 9)), 'frame': b.i32(a + 12)})
    return {'resumes': res, 'settings': st}


def treasure_box(b, tpl, cur_map):
    opend = b.arr('u32', 0, 64) + [0] * 192
    def rnd(base):
        out = []
        for i in range(32):
            a = base + 0x74 * i
            out.append({'mapid': b.s(a, 16), 'max': b.i32(a + 16),
                        'list': [{'index': b.i32(a + 20 + 12 * k), 'row': b.i32(a + 24 + 12 * k),
                                  'column': b.i32(a + 28 + 12 * k)} for k in range(8)]})
        return out
    return {'opend': opend, 'normal': rnd(0x100), 'search': rnd(0xf80),
            'location': cur_map, 'openRandomData': [0] * 32}


def chat_link(b, tpl):
    return {'booted': b.arr('u8', 0, 256), 'registered': b.arr('u8', 0x100, 256)}


def item_manager(b, tpl):
    return {
        'mItemNum': {'mItemDataNumArray': b.arr('u8', 0, 6144)},
        'mNewItemID': {'mNewItemIDArray': b.arr('u32', 0x2000, 256)},
        'mItemGetFlag': {'mItemGetFlagArray': b.arr('u8', 0x2400, 768)},
        'mBuildNewFlag': {'mBuildNewFlagArray': b.arr('u8', 0x2700, 768)},
        # PS3 DLC use flags (0x2a00) use PS3 DLC numbers; the PC game reads them as other
        # DLC and shows "DLC not found". Clear them: the game then gives the owned PC DLC
        # items again on load (user-tested).
        'mDownloadContentsUseFlag': {'mDownloadContentsUseFlag': [0] * len(
            tpl['mDownloadContentsUseFlag']['mDownloadContentsUseFlag'])},
        'mNewStackItemID': {'mNewStackItemIDArray': b.arr('u32', 0x2a40, 32)},
        'mDLCCheckItemID': copy.deepcopy(tpl['mDLCCheckItemID']),
    }


def auto_item(b, tpl):
    return {'mVersion': b.i32(0), 'mAutoItemSlotData': [
        {'mIsValid': bool(b.u8(4 + 16 * i)), 'mItemId': b.i32(8 + 16 * i),
         'mAutoItemDataId': b.i32(12 + 16 * i), 'mItemLimitNum': b.i32(16 + 16 * i)}
        for i in range(20)]}


def enemy_profile(b, tpl):
    return {'mVersion': b.i32(0), 'mEnemyProfileData': [
        {'mFlag': b.u32(4 + 16 * i), 'mElementOpen': b.u32(8 + 16 * i),
         'mData': b.arr('i32', 12 + 16 * i, 2)} for i in range(1024)]}


def party_order(b, tpl):
    return {'mPartyOrderData': {
        'mVersion': b.u32(0), 'mTop': b.u32(4), 'mOrder': b.arr('u32', 8, 6),
        'mOrderBackup': b.arr('u32', 0x20, 30),
        'mOrderStack': [{'mPartyId': b.u32(0x98 + 8 * i), 'mOrder': b.u32(0x9c + 8 * i)}
                        for i in range(6)]}}

# ---------------------------------------------------------------- main

def dumps(o):
    return json.dumps(o, separators=(',', ':'), ensure_ascii=False)


def convert(save, sfo, icon, template_pc):
    from .sfo import parse as sfo_parse
    T = toc(save)
    tpl = template_pc
    tb = {x['Key']: x['Value'] for x in tpl['mSaveBlockData']}
    tj = {k: (json.loads(v) if v else None) for k, v in tb.items()}
    cm = change_map(T['ChangeMap'], tj['ChangeMap'])
    cur_map = cm['map']
    conv = {
        'PARTY_PROFILE_SAVE_DATA': lambda: party_profile(T['PARTY_PROFILE_SAVE_DATA'], tj['PARTY_PROFILE_SAVE_DATA']),
        'ChangeMap': lambda: cm,
        'Scenario': lambda: scenario(T['Scenario'], tj['Scenario']),
        'PLAY_RECORD_SAVE_DATA': lambda: play_record(T['PLAY_RECORD_SAVE_DATA'], tj['PLAY_RECORD_SAVE_DATA']),
        'MapLink': lambda: map_link(T['MapLink'], None),
        'MapLinkList': lambda: map_link_list(T['MapLinkList'], None),
        'NpcLayoutList': lambda: npc_layout(T['NpcLayoutList'], None),
        'EncountSymbol': lambda: encount_symbol(T['EncountSymbol'], None),
        'TreasureBox': lambda: treasure_box(T['TreasureBox'], None, cur_map),
        'ChatLinkList': lambda: chat_link(T['ChatLinkList'], None),
        'SAVE_DATA_ID_ITEM_DATA_MANAGER': lambda: item_manager(T['SAVE_DATA_ID_ITEM_DATA_MANAGER'], tj['SAVE_DATA_ID_ITEM_DATA_MANAGER']),
        'AUTO_ITEM_SLOT_SAVE_DATA': lambda: auto_item(T['AUTO_ITEM_SLOT_SAVE_DATA'], None),
        'ENEMY_PROFILE_SAVE_DATA': lambda: enemy_profile(T['ENEMY_PROFILE_SAVE_DATA'], None),
        'PARTY_ORDER_SAVE_DATA': lambda: party_order(T['PARTY_ORDER_SAVE_DATA'], None),
    }
    for n in range(1, 7):
        k = 'PLAYER_%d_STATUS_SAVE_DATA' % n
        conv[k] = (lambda k=k: player_status(T[k], tj[k]))
    for n in range(4):
        k = 'PLAYER_%d_SAVE_DATA' % n
        conv[k] = (lambda k=k: player_save(T[k], tj[k]))
    blocks, used = [], {}
    for x in tpl['mSaveBlockData']:
        k = x['Key']
        if k in conv:
            v = conv[k](); used[k] = v
            blocks.append({'Key': k, 'Value': dumps(v)})
        else:   # PC-only or empty blocks: keep the PC template value
            blocks.append({'Key': k, 'Value': x['Value']})
    sc, pp = used['Scenario'], used['PARTY_PROFILE_SAVE_DATA']['mPartyProfileData']
    # the save list shows the route hero (Jude = 1, Milla = 2), as the PS3 DETAIL line does
    leader = next((used['PLAYER_%d_STATUS_SAVE_DATA' % n]['mPlayerStatusData']['mStatus']
                   for n in range(1, 7)
                   if used['PLAYER_%d_STATUS_SAVE_DATA' % n]['mPlayerStatusData']['mStatus']['partyID'] == sc['route']), None)
    meta = sfo_parse(sfo)
    out = {
        'mSaveDataType': 0,
        'mVersion': tpl['mVersion'],
        'mSaveBlockData': blocks,
        'mSaveListParam': meta.get('SAVEDATA_LIST_PARAM', tpl['mSaveListParam']),
        'mScreenCaputure': list(icon),
        'mDateTime': datetime.datetime.now().strftime('%Y/%m/%d %H:%M'),
        'mMapID': cur_map,
        'mLevel': leader['level'] if leader else 1,
        'mPlayTime': pp['mTotalPlayTime'],
        'mRoutePartyID': sc['route'],
        'mIsGameClearMark': ('★' in meta.get('SUB_TITLE', '')) or bool(pp['mGameClearCountJUR'] or pp['mGameClearCountMIR']),
        'mSscenarioFlag': sc['flag'],
        'mDLCUsedData': tpl['mDLCUsedData'],
        'mDLCHaveData': tpl['mDLCHaveData'],
    }
    order_keys = list(tpl.keys())
    return {k: out[k] for k in order_keys if k in out}, meta, leader


