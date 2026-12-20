import json
from pathlib import Path

from models import WordBank


DATA_FILE = Path(__file__).resolve().parent / "data" / "word_bank.json"


CET4_WORDS = [
    {"word": "abandon", "phonetic": "/əˈbændən/", "meaning": "v. 放弃，抛弃"},
    {"word": "ability", "phonetic": "/əˈbɪləti/", "meaning": "n. 能力，才能"},
    {"word": "abroad", "phonetic": "/əˈbrɔːd/", "meaning": "adv. 在国外，到国外"},
    {"word": "absence", "phonetic": "/ˈæbsəns/", "meaning": "n. 缺席，缺少"},
    {"word": "absolute", "phonetic": "/ˈæbsəluːt/", "meaning": "adj. 绝对的，完全的"},
    {"word": "absorb", "phonetic": "/əbˈzɔːb/", "meaning": "v. 吸收，理解"},
    {"word": "abstract", "phonetic": "/ˈæbstrækt/", "meaning": "adj. 抽象的 n. 摘要"},
    {"word": "abundant", "phonetic": "/əˈbʌndənt/", "meaning": "adj. 丰富的，充裕的"},
    {"word": "academy", "phonetic": "/əˈkædəmi/", "meaning": "n. 学院，研究院"},
    {"word": "accelerate", "phonetic": "/əkˈseləreɪt/", "meaning": "v. 加速，促进"},
    {"word": "access", "phonetic": "/ˈækses/", "meaning": "n. 通道，使用权 v. 访问"},
    {"word": "accident", "phonetic": "/ˈæksɪdənt/", "meaning": "n. 事故，意外"},
    {"word": "accompany", "phonetic": "/əˈkʌmpəni/", "meaning": "v. 陪伴，伴随"},
    {"word": "accomplish", "phonetic": "/əˈkʌmplɪʃ/", "meaning": "v. 完成，实现"},
    {"word": "according", "phonetic": "/əˈkɔːdɪŋ/", "meaning": "prep. 根据，按照"},
    {"word": "account", "phonetic": "/əˈkaʊnt/", "meaning": "n. 账户，解释 v. 说明"},
    {"word": "accurate", "phonetic": "/ˈækjərət/", "meaning": "adj. 准确的，精确的"},
    {"word": "accuse", "phonetic": "/əˈkjuːz/", "meaning": "v. 指责，控告"},
    {"word": "achieve", "phonetic": "/əˈtʃiːv/", "meaning": "v. 实现，达到"},
    {"word": "acknowledge", "phonetic": "/əkˈnɒlɪdʒ/", "meaning": "v. 承认，致谢"},
    {"word": "acquire", "phonetic": "/əˈkwaɪə/", "meaning": "v. 获得，取得"},
    {"word": "adapt", "phonetic": "/əˈdæpt/", "meaning": "v. 适应，改编"},
    {"word": "adequate", "phonetic": "/ˈædɪkwət/", "meaning": "adj. 充足的，足够的"},
    {"word": "adjust", "phonetic": "/əˈdʒʌst/", "meaning": "v. 调整，调节"},
    {"word": "administration", "phonetic": "/ədˌmɪnɪˈstreɪʃn/", "meaning": "n. 管理，行政"},
    {"word": "admire", "phonetic": "/ədˈmaɪə/", "meaning": "v. 钦佩，欣赏"},
    {"word": "admit", "phonetic": "/ədˈmɪt/", "meaning": "v. 承认，准许进入"},
    {"word": "adopt", "phonetic": "/əˈdɒpt/", "meaning": "v. 采用，收养"},
    {"word": "advance", "phonetic": "/ədˈvɑːns/", "meaning": "v./n. 前进，进步"},
    {"word": "advantage", "phonetic": "/ədˈvɑːntɪdʒ/", "meaning": "n. 优势，有利条件"},
    {"word": "adventure", "phonetic": "/ədˈventʃə/", "meaning": "n. 冒险，奇遇"},
    {"word": "advertise", "phonetic": "/ˈædvətaɪz/", "meaning": "v. 做广告，宣传"},
    {"word": "advice", "phonetic": "/ədˈvaɪs/", "meaning": "n. 建议，忠告"},
    {"word": "affect", "phonetic": "/əˈfekt/", "meaning": "v. 影响，感染"},
    {"word": "afford", "phonetic": "/əˈfɔːd/", "meaning": "v. 买得起，承担得起"},
    {"word": "agency", "phonetic": "/ˈeɪdʒənsi/", "meaning": "n. 代理，机构"},
    {"word": "agenda", "phonetic": "/əˈdʒendə/", "meaning": "n. 议程，日程表"},
    {"word": "aggressive", "phonetic": "/əˈɡresɪv/", "meaning": "adj. 侵略的，积极的"},
    {"word": "agreement", "phonetic": "/əˈɡriːmənt/", "meaning": "n. 协议，一致"},
    {"word": "agriculture", "phonetic": "/ˈæɡrɪkʌltʃə/", "meaning": "n. 农业，农学"},
    {"word": "alarm", "phonetic": "/əˈlɑːm/", "meaning": "n. 警报 v. 使惊恐"},
    {"word": "alcohol", "phonetic": "/ˈælkəhɒl/", "meaning": "n. 酒精，酒"},
    {"word": "alert", "phonetic": "/əˈlɜːt/", "meaning": "adj. 警觉的 v. 提醒"},
    {"word": "allocate", "phonetic": "/ˈæləkeɪt/", "meaning": "v. 分配，拨出"},
    {"word": "allow", "phonetic": "/əˈlaʊ/", "meaning": "v. 允许，准许"},
    {"word": "alter", "phonetic": "/ˈɔːltə/", "meaning": "v. 改变，更改"},
    {"word": "alternative", "phonetic": "/ɔːlˈtɜːnətɪv/", "meaning": "adj. 替代的 n. 选择"},
    {"word": "altitude", "phonetic": "/ˈæltɪtjuːd/", "meaning": "n. 海拔，高度"},
    {"word": "amaze", "phonetic": "/əˈmeɪz/", "meaning": "v. 使惊奇，使惊愕"},
    {"word": "ambition", "phonetic": "/æmˈbɪʃn/", "meaning": "n. 野心，抱负"},
    {"word": "amount", "phonetic": "/əˈmaʊnt/", "meaning": "n. 数量 v. 总计"},
    {"word": "analyze", "phonetic": "/ˈænəlaɪz/", "meaning": "v. 分析，解析"},
    {"word": "ancient", "phonetic": "/ˈeɪnʃənt/", "meaning": "adj. 古代的，古老的"},
    {"word": "announce", "phonetic": "/əˈnaʊns/", "meaning": "v. 宣布，宣告"},
    {"word": "annual", "phonetic": "/ˈænjuəl/", "meaning": "adj. 每年的，年度的"},
    {"word": "anticipate", "phonetic": "/ænˈtɪsɪpeɪt/", "meaning": "v. 预料，预期"},
    {"word": "anxiety", "phonetic": "/æŋˈzaɪəti/", "meaning": "n. 焦虑，渴望"},
    {"word": "apologize", "phonetic": "/əˈpɒlədʒaɪz/", "meaning": "v. 道歉，谢罪"},
    {"word": "apparent", "phonetic": "/əˈpærənt/", "meaning": "adj. 明显的，表面上的"},
    {"word": "appeal", "phonetic": "/əˈpiːl/", "meaning": "v./n. 呼吁，吸引"},
    {"word": "appoint", "phonetic": "/əˈpɔɪnt/", "meaning": "v. 任命，约定"},
    {"word": "appreciate", "phonetic": "/əˈpriːʃieɪt/", "meaning": "v. 欣赏，感激"},
    {"word": "approach", "phonetic": "/əˈprəʊtʃ/", "meaning": "v. 接近 n. 方法"},
    {"word": "appropriate", "phonetic": "/əˈprəʊpriət/", "meaning": "adj. 适当的，恰当的"},
    {"word": "approve", "phonetic": "/əˈpruːv/", "meaning": "v. 批准，赞成"},
    {"word": "argue", "phonetic": "/ˈɑːɡjuː/", "meaning": "v. 争论，主张"},
    {"word": "arise", "phonetic": "/əˈraɪz/", "meaning": "v. 出现，产生"},
    {"word": "arrange", "phonetic": "/əˈreɪndʒ/", "meaning": "v. 安排，整理"},
    {"word": "arrest", "phonetic": "/əˈrest/", "meaning": "v./n. 逮捕，拘留"},
    {"word": "artificial", "phonetic": "/ˌɑːtɪˈfɪʃl/", "meaning": "adj. 人造的，人工的"},
    {"word": "assemble", "phonetic": "/əˈsembl/", "meaning": "v. 集合，组装"},
    {"word": "assess", "phonetic": "/əˈses/", "meaning": "v. 评估，评价"},
    {"word": "assign", "phonetic": "/əˈsaɪn/", "meaning": "v. 分配，指派"},
    {"word": "assist", "phonetic": "/əˈsɪst/", "meaning": "v. 帮助，协助"},
    {"word": "associate", "phonetic": "/əˈsəʊsieɪt/", "meaning": "v. 联系，交往"},
    {"word": "assume", "phonetic": "/əˈsjuːm/", "meaning": "v. 假定，承担"},
    {"word": "assure", "phonetic": "/əˈʃʊə/", "meaning": "v. 保证，使确信"},
    {"word": "atmosphere", "phonetic": "/ˈætməsfɪə/", "meaning": "n. 大气，氛围"},
    {"word": "attach", "phonetic": "/əˈtætʃ/", "meaning": "v. 附上，贴上"},
    {"word": "attain", "phonetic": "/əˈteɪn/", "meaning": "v. 达到，获得"},
    {"word": "attempt", "phonetic": "/əˈtempt/", "meaning": "v./n. 尝试，企图"},
    {"word": "attend", "phonetic": "/əˈtend/", "meaning": "v. 出席，参加"},
    {"word": "attitude", "phonetic": "/ˈætɪtjuːd/", "meaning": "n. 态度，看法"},
    {"word": "attract", "phonetic": "/əˈtrækt/", "meaning": "v. 吸引，引起"},
    {"word": "attribute", "phonetic": "/əˈtrɪbjuːt/", "meaning": "v. 归因于 n. 属性"},
    {"word": "audience", "phonetic": "/ˈɔːdiəns/", "meaning": "n. 观众，听众"},
    {"word": "authority", "phonetic": "/ɔːˈθɒrəti/", "meaning": "n. 权威，当局"},
    {"word": "available", "phonetic": "/əˈveɪləbl/", "meaning": "adj. 可获得的，有空的"},
    {"word": "average", "phonetic": "/ˈævərɪdʒ/", "meaning": "adj. 平均的 n. 平均数"},
    {"word": "avoid", "phonetic": "/əˈvɔɪd/", "meaning": "v. 避免，避开"},
    {"word": "award", "phonetic": "/əˈwɔːd/", "meaning": "n. 奖品 v. 授予"},
    {"word": "aware", "phonetic": "/əˈweə/", "meaning": "adj. 意识到的，知道的"},
    {"word": "awkward", "phonetic": "/ˈɔːkwəd/", "meaning": "adj. 尴尬的，笨拙的"},
    {"word": "background", "phonetic": "/ˈbækɡraʊnd/", "meaning": "n. 背景，经历"},
    {"word": "balance", "phonetic": "/ˈbæləns/", "meaning": "n. 平衡 v. 权衡"},
    {"word": "ban", "phonetic": "/bæn/", "meaning": "v./n. 禁止，禁令"},
    {"word": "barrier", "phonetic": "/ˈbæriə/", "meaning": "n. 障碍，屏障"},
    {"word": "basic", "phonetic": "/ˈbeɪsɪk/", "meaning": "adj. 基本的，基础的"},
    {"word": "benefit", "phonetic": "/ˈbenɪfɪt/", "meaning": "n. 利益 v. 有益于"},
    {"word": "campaign", "phonetic": "/kæmˈpeɪn/", "meaning": "n. 运动，战役"},
]


CET6_WORDS = [
    {"word": "abolish", "phonetic": "/əˈbɒlɪʃ/", "meaning": "v. 废除，废止"},
    {"word": "abrupt", "phonetic": "/əˈbrʌpt/", "meaning": "adj. 突然的，唐突的"},
    {"word": "absurd", "phonetic": "/əbˈsɜːd/", "meaning": "adj. 荒谬的，可笑的"},
    {"word": "abundance", "phonetic": "/əˈbʌndəns/", "meaning": "n. 丰富，充裕"},
    {"word": "accommodate", "phonetic": "/əˈkɒmədeɪt/", "meaning": "v. 容纳，适应"},
    {"word": "acquaint", "phonetic": "/əˈkweɪnt/", "meaning": "v. 使熟悉，使了解"},
    {"word": "acute", "phonetic": "/əˈkjuːt/", "meaning": "adj. 严重的，敏锐的"},
    {"word": "adhere", "phonetic": "/ədˈhɪə/", "meaning": "v. 坚持，粘附"},
    {"word": "adjacent", "phonetic": "/əˈdʒeɪsnt/", "meaning": "adj. 邻近的，毗邻的"},
    {"word": "adjoin", "phonetic": "/əˈdʒɔɪn/", "meaning": "v. 毗连，靠近"},
    {"word": "administer", "phonetic": "/ədˈmɪnɪstə/", "meaning": "v. 管理，执行"},
    {"word": "adolescent", "phonetic": "/ˌædəˈlesnt/", "meaning": "adj. 青春期的 n. 青少年"},
    {"word": "advent", "phonetic": "/ˈædvent/", "meaning": "n. 到来，出现"},
    {"word": "adverse", "phonetic": "/ˈædvɜːs/", "meaning": "adj. 不利的，相反的"},
    {"word": "advocate", "phonetic": "/ˈædvəkeɪt/", "meaning": "v. 提倡 n. 拥护者"},
    {"word": "aesthetic", "phonetic": "/iːsˈθetɪk/", "meaning": "adj. 美学的，审美的"},
    {"word": "affiliate", "phonetic": "/əˈfɪlieɪt/", "meaning": "v. 使隶属 n. 分支机构"},
    {"word": "affirm", "phonetic": "/əˈfɜːm/", "meaning": "v. 断言，确认"},
    {"word": "afflict", "phonetic": "/əˈflɪkt/", "meaning": "v. 折磨，使痛苦"},
    {"word": "aggravate", "phonetic": "/ˈæɡrəveɪt/", "meaning": "v. 加重，恶化"},
    {"word": "agitation", "phonetic": "/ˌædʒɪˈteɪʃn/", "meaning": "n. 激动，煽动"},
    {"word": "alleviate", "phonetic": "/əˈliːvieɪt/", "meaning": "v. 减轻，缓解"},
    {"word": "ambiguous", "phonetic": "/æmˈbɪɡjuəs/", "meaning": "adj. 模糊的，模棱两可的"},
    {"word": "ambitious", "phonetic": "/æmˈbɪʃəs/", "meaning": "adj. 有抱负的，野心勃勃的"},
    {"word": "amend", "phonetic": "/əˈmend/", "meaning": "v. 修改，修正"},
    {"word": "ample", "phonetic": "/ˈæmpl/", "meaning": "adj. 丰富的，足够的"},
    {"word": "analogy", "phonetic": "/əˈnælədʒi/", "meaning": "n. 类比，相似"},
    {"word": "anonymous", "phonetic": "/əˈnɒnɪməs/", "meaning": "adj. 匿名的，无名的"},
    {"word": "apparatus", "phonetic": "/ˌæpəˈreɪtəs/", "meaning": "n. 装置，设备"},
    {"word": "appease", "phonetic": "/əˈpiːz/", "meaning": "v. 平息，安抚"},
    {"word": "appendix", "phonetic": "/əˈpendɪks/", "meaning": "n. 附录，阑尾"},
    {"word": "applaud", "phonetic": "/əˈplɔːd/", "meaning": "v. 鼓掌，称赞"},
    {"word": "appraisal", "phonetic": "/əˈpreɪzl/", "meaning": "n. 评价，评估"},
    {"word": "apprehend", "phonetic": "/ˌæprɪˈhend/", "meaning": "v. 理解，逮捕"},
    {"word": "apt", "phonetic": "/æpt/", "meaning": "adj. 恰当的，有…倾向的"},
    {"word": "arbitrary", "phonetic": "/ˈɑːbɪtrəri/", "meaning": "adj. 任意的，武断的"},
    {"word": "arc", "phonetic": "/ɑːk/", "meaning": "n. 弧，弧形"},
    {"word": "arch", "phonetic": "/ɑːtʃ/", "meaning": "n. 拱门 v. 拱起"},
    {"word": "arena", "phonetic": "/əˈriːnə/", "meaning": "n. 竞技场，舞台"},
    {"word": "arrogant", "phonetic": "/ˈærəɡənt/", "meaning": "adj. 傲慢的，自大的"},
    {"word": "articulate", "phonetic": "/ɑːˈtɪkjələt/", "meaning": "adj. 善于表达的 v. 清晰表达"},
    {"word": "ascend", "phonetic": "/əˈsend/", "meaning": "v. 上升，攀登"},
    {"word": "ascertain", "phonetic": "/ˌæsəˈteɪn/", "meaning": "v. 查明，确定"},
    {"word": "ascribe", "phonetic": "/əˈskraɪb/", "meaning": "v. 归因于，归咎于"},
    {"word": "assault", "phonetic": "/əˈsɔːlt/", "meaning": "v./n. 攻击，袭击"},
    {"word": "assert", "phonetic": "/əˈsɜːt/", "meaning": "v. 断言，维护"},
    {"word": "assimilate", "phonetic": "/əˈsɪməleɪt/", "meaning": "v. 吸收，同化"},
    {"word": "assurance", "phonetic": "/əˈʃʊərəns/", "meaning": "n. 保证，自信"},
    {"word": "astronomy", "phonetic": "/əˈstrɒnəmi/", "meaning": "n. 天文学"},
    {"word": "asylum", "phonetic": "/əˈsaɪləm/", "meaning": "n. 庇护，收容所"},
    {"word": "attendant", "phonetic": "/əˈtendənt/", "meaning": "n. 服务员，随从"},
    {"word": "attentive", "phonetic": "/əˈtentɪv/", "meaning": "adj. 注意的，体贴的"},
    {"word": "augment", "phonetic": "/ɔːɡˈment/", "meaning": "v. 增加，扩大"},
    {"word": "authentic", "phonetic": "/ɔːˈθentɪk/", "meaning": "adj. 真正的，真实的"},
    {"word": "authorize", "phonetic": "/ˈɔːθəraɪz/", "meaning": "v. 授权，批准"},
    {"word": "autonomy", "phonetic": "/ɔːˈtɒnəmi/", "meaning": "n. 自治，自主权"},
    {"word": "avail", "phonetic": "/əˈveɪl/", "meaning": "v. 有用 n. 效用"},
    {"word": "avert", "phonetic": "/əˈvɜːt/", "meaning": "v. 避免，转移"},
    {"word": "aviation", "phonetic": "/ˌeɪviˈeɪʃn/", "meaning": "n. 航空，飞行"},
    {"word": "axis", "phonetic": "/ˈæksɪs/", "meaning": "n. 轴，轴线"},
    {"word": "bachelor", "phonetic": "/ˈbætʃələ/", "meaning": "n. 学士，单身汉"},
    {"word": "badge", "phonetic": "/bædʒ/", "meaning": "n. 徽章，标记"},
    {"word": "baffle", "phonetic": "/ˈbæfl/", "meaning": "v. 使困惑，难住"},
    {"word": "bald", "phonetic": "/bɔːld/", "meaning": "adj. 秃头的，光秃的"},
    {"word": "ballet", "phonetic": "/ˈbæleɪ/", "meaning": "n. 芭蕾舞"},
    {"word": "banquet", "phonetic": "/ˈbæŋkwɪt/", "meaning": "n. 宴会，盛宴"},
    {"word": "barren", "phonetic": "/ˈbærən/", "meaning": "adj. 贫瘠的，不孕的"},
    {"word": "basement", "phonetic": "/ˈbeɪsmənt/", "meaning": "n. 地下室"},
    {"word": "batch", "phonetic": "/bætʃ/", "meaning": "n. 一批，一组"},
    {"word": "bearing", "phonetic": "/ˈbeərɪŋ/", "meaning": "n. 关系，举止"},
    {"word": "beforehand", "phonetic": "/bɪˈfɔːhænd/", "meaning": "adv. 预先，事先"},
    {"word": "betray", "phonetic": "/bɪˈtreɪ/", "meaning": "v. 背叛，泄露"},
    {"word": "bewilder", "phonetic": "/bɪˈwɪldə/", "meaning": "v. 使迷惑，使糊涂"},
    {"word": "bias", "phonetic": "/ˈbaɪəs/", "meaning": "n. 偏见，偏心"},
    {"word": "bibliography", "phonetic": "/ˌbɪbliˈɒɡrəfi/", "meaning": "n. 参考书目"},
    {"word": "bizarre", "phonetic": "/bɪˈzɑː/", "meaning": "adj. 奇异的，古怪的"},
    {"word": "blaze", "phonetic": "/bleɪz/", "meaning": "n. 火焰 v. 燃烧"},
    {"word": "bleak", "phonetic": "/bliːk/", "meaning": "adj. 荒凉的，黯淡的"},
    {"word": "bless", "phonetic": "/bles/", "meaning": "v. 祝福，保佑"},
    {"word": "blossom", "phonetic": "/ˈblɒsəm/", "meaning": "n. 花 v. 开花"},
    {"word": "blunder", "phonetic": "/ˈblʌndə/", "meaning": "n. 大错 v. 犯错误"},
    {"word": "blunt", "phonetic": "/blʌnt/", "meaning": "adj. 钝的，直率的"},
    {"word": "bonus", "phonetic": "/ˈbəʊnəs/", "meaning": "n. 奖金，红利"},
    {"word": "boom", "phonetic": "/buːm/", "meaning": "v. 繁荣，轰鸣"},
    {"word": "bounce", "phonetic": "/baʊns/", "meaning": "v. 弹起，反弹"},
    {"word": "boycott", "phonetic": "/ˈbɔɪkɒt/", "meaning": "v./n. 抵制"},
    {"word": "brace", "phonetic": "/breɪs/", "meaning": "v. 支撑，振作"},
    {"word": "bracket", "phonetic": "/ˈbrækɪt/", "meaning": "n. 括号，等级"},
    {"word": "breakdown", "phonetic": "/ˈbreɪkdaʊn/", "meaning": "n. 故障，崩溃"},
    {"word": "bribe", "phonetic": "/braɪb/", "meaning": "v./n. 贿赂"},
    {"word": "brisk", "phonetic": "/brɪsk/", "meaning": "adj. 轻快的，兴隆的"},
    {"word": "brittle", "phonetic": "/ˈbrɪtl/", "meaning": "adj. 易碎的，脆弱的"},
    {"word": "brochure", "phonetic": "/ˈbrəʊʃə/", "meaning": "n. 小册子，手册"},
    {"word": "bronze", "phonetic": "/brɒnz/", "meaning": "n. 青铜 adj. 青铜色的"},
    {"word": "bruise", "phonetic": "/bruːz/", "meaning": "n. 瘀伤 v. 撞伤"},
    {"word": "brutal", "phonetic": "/ˈbruːtl/", "meaning": "adj. 残忍的，野蛮的"},
]


def _load_extra_words():
    """读取扩展词库（data/word_bank.json，来源：ECDICT + qwerty-learner 四六级词表）"""
    if not DATA_FILE.exists():
        return [], []
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"[WARN] 扩展词库读取失败，跳过: {e}")
        return [], []
    return data.get("CET4", []), data.get("CET6", [])


def init_seed_words(db):
    """增量灌入词库种子，已存在的单词自动跳过，接收外部传入的db会话"""
    try:
        existing = {w[0].strip().lower() for w in db.query(WordBank.word).all()}
        extra4, extra6 = _load_extra_words()
        added = 0

        for level, base_words, extra_words in (
            ("CET4", CET4_WORDS, extra4),
            ("CET6", CET6_WORDS, extra6),
        ):
            for item in list(base_words) + list(extra_words):
                word = str(item.get("word", "")).strip()
                if not word:
                    continue
                key = word.lower()
                if key in existing:
                    continue
                existing.add(key)
                db.add(WordBank(
                    word=word,
                    phonetic=item.get("phonetic", ""),
                    meaning=item.get("meaning", ""),
                    level=level
                ))
                added += 1

        db.commit()
        print(f"[OK] 词库种子同步完成，本次新增 {added} 词")
    except Exception as e:
        db.rollback()
        print(f"[ERROR] 同步失败: {e}")
