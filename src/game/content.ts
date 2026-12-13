/**
 * 游戏里所有“关于我”的内容都在这个文件里。
 * 每个物件对应小屋里的 INT_<id> 锚点。答对拿到统一红色铃铛挂饰；每题只能答一次。
 */

export type Item = {
  id: string
  /** 摆件名字，走近时显示 */
  name: string
  /** 挂饰上的图案（统一红色铃铛阶段可先共用） */
  emoji: string
  /** 挂饰玻璃球的颜色 */
  color: string
  question: string
  options: string[]
  /** 正确答案在 options 里的下标，从 0 开始 */
  answer: number
  /** 每个选项选中后的反馈文案，与 options 一一对应 */
  feedback: string[]
}

/** 答对后统一的红色挂饰色 */
export const ORNAMENT_RED = '#c9433a'

export const items: Item[] = [
  {
    id: 'record',
    name: '唱片机',
    emoji: '🔔',
    color: ORNAMENT_RED,
    question: '我的年度歌手？',
    options: ['万妮达', '王嘉尔', 'itzy'],
    answer: 0,
    feedback: ['明年巡演见，梦回排位后巷～', '我担的歌今年真没听哈哈哈哈', '今年在新加坡看了巡演，状态好极了！'],
  },
  {
    id: 'reindeer',
    name: '麋鹿',
    emoji: '🔔',
    color: ORNAMENT_RED,
    question: '我今年最高兴的一件事情是什么?',
    options: ['终于谈恋爱了', '去梦校读研', '看王嘉尔演唱会'],
    answer: 1,
    feedback: ['然后火速分手了啊啊啊啊啊啊啊，祝朋友们都感情顺利哇', 'YES！！！祝你上岸！', '没抢到，祝你有追星运'],
  },
  {
    id: 'cat',
    name: '小猫',
    emoji: '🔔',
    color: ORNAMENT_RED,
    question: '我觉得梦是什么颜色的？',
    options: ['红色', '紫色', '蓝色'],
    answer: 2,
    feedback: ['星期一是红色的怎么说呢？对于我一切都是新鲜的', '确实挺fantasy的，有韵味', 'BLUE HOUR是我觉得最接近梦的时刻'],
  },
  {
    id: 'book',
    name: '书本',
    emoji: '🔔',
    color: ORNAMENT_RED,
    question: '我今年看的最喜欢的书?',
    options: ['《甲马》', '教科书', '小红书'],
    answer: 2,
    feedback: ['我怎么会看正经书啊！但是这本小说挺有意思的！', '我是上学威龙，上学都没空', '嗯！（理直气壮）'],
  },
  {
    id: 'wreath',
    name: '圣诞花环',
    emoji: '🔔',
    color: ORNAMENT_RED,
    question: '我手机电量到多少才会出门？',
    options: ['10%电也出门', '80%变绿', '必须充满！！'],
    answer: 0,
    feedback: ['跟我出过门的都知道......', '害，我心很大的', '咋可能哈哈哈哈哈'],
  },
  {
    id: 'snowglobe',
    name: '水晶球',
    emoji: '🔔',
    color: ORNAMENT_RED,
    question: '最想回到哪段时光？',
    options: ['高考', '幼儿园', '现在就挺好'],
    answer: 2,
    feedback: ['其实高考我觉得不痛苦，但回去真也没必要', '不要不要，还是长大舒服', '对啊，我觉得我这辈子没有哪一刻比现在更好了，过去的就让它过去吧'],
  },
  {
    id: 'cocoa',
    name: '热可可',
    emoji: '🔔',
    color: ORNAMENT_RED,
    question: '我最爱喝的饮料？',
    options: ['饼干奶茶', '羽衣甘蓝柠檬茶', 'QQ莓莓嗨波'],
    answer: 1,
    feedback: ['（干掉一个姜饼人放进奶茶里）其实我爱，但不是最爱', "I'LL MAKE U LEMONADE", '我乱造的嘻嘻！'],
  },
  {
    id: 'stocking',
    name: '圣诞袜',
    emoji: '🔔',
    color: ORNAMENT_RED,
    question: '最近让你改变最大的一件事情？',
    options: ['独自在国外生活', '在西双版纳经营民宿', '第一次谈恋爱！'],
    answer: 1,
    feedback: ['并没有，好像没啥区别', '完全是，高频率地和人沟通协作，从学生到社会人的转变', '可能改变了一点吧maybe？'],
  },
  {
    id: 'santa',
    name: '圣诞老人',
    emoji: '🔔',
    color: ORNAMENT_RED,
    question: '最近有没有新的爱好？',
    options: ['Afro舞蹈', '拼豆', '潜水'],
    answer: 0,
    feedback: ['好喜欢afro风格的舞蹈和歌曲！', '玩了3次就不想玩了', '以前很喜欢的，现在发现人越来越宅了，根本不想出去旅游了'],
  },
]

export const ending = {
  title: '圣诞快乐',
  letter: [] as string[],
  signature: '',
}

/** 门口信箱里的那封信。改这里的字，游戏里会一个字一个字写出来。 */
export const mailboxLetter = {
  hint: '请到邮箱处查看，有一封给你的信',
  text: `Hi!!!亲爱的朋友：
又是一年圣诞节啦！其实每年12月都是特别忙碌的时候，我知道会有很多考试或者人生的重大决策需要在这个时候完成。过往的很多时间里，我都没有能真正安心的过一个圣诞。但是在经历了人生23个圣诞后，我越来越觉得珍惜作为人类的特权，好好享受无聊的闲暇时光，可能才是终极奥义。这么说可能有些傲慢，AGI时代的来临，催生了太多焦虑。但人与人之间最真诚、最美好的信任始终是真正的奢侈品。希望大家新的一年吃好饭、睡好觉，如果心想不能事成，我也尽我最大的可能祝你有想做的事都有机会去做，我们都有无限可能！❤️`,
}
