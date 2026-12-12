-- p.lang comes from the player's launcher. Servers without that field use English.
local words = {
  en = {"Welcome, %s! Type /online to see who's here.", "%d online: %s"},
  ru = {"Добро пожаловать, %s! Напиши /online, чтобы узнать, кто в сети.", "В сети (%d): %s"},
  de = {"Willkommen, %s! Mit /online siehst du, wer da ist.", "Online (%d): %s"},
  fr = {"Bienvenue, %s ! Tape /online pour voir qui est là.", "En ligne (%d) : %s"},
  es = {"¡Hola, %s! Escribe /online para ver quién está aquí.", "En línea (%d): %s"},
  pt = {"Olá, %s! Usa /online para ver quem está aqui.", "Online (%d): %s"},
  it = {"Ciao, %s! Scrivi /online per vedere chi c'è.", "Online (%d): %s"},
  pl = {"Witaj, %s! Wpisz /online, żeby sprawdzić, kto jest w grze.", "W grze (%d): %s"},
  uk = {"Вітаємо, %s! Введи /online, щоб побачити, хто в мережі.", "У мережі (%d): %s"},
  tr = {"Hoş geldin, %s! Kimlerin burada olduğunu görmek için /online yaz.", "Çevrimiçi (%d): %s"},
  nl = {"Welkom, %s! Typ /online om te zien wie er is.", "Online (%d): %s"},
  ja = {"ようこそ、%s！ /online で参加者を確認できます。", "オンライン（%d人）：%s"},
  ko = {"%s님, 환영합니다! /online 명령으로 접속자를 확인하세요.", "접속 중(%d명): %s"},
  zh = {"欢迎，%s！输入 /online 查看在线玩家。", "在线（%d 人）：%s"},
  ["zh-TW"] = {"歡迎，%s！輸入 /online 查看線上玩家。", "線上（%d 人）：%s"},
  ar = {"أهلًا، %s! اكتب /online لمعرفة من هنا.", "المتصلون (%d): %s"},
  hi = {"स्वागत है, %s! यहाँ कौन है, यह देखने के लिए /online लिखें।", "ऑनलाइन (%d): %s"},
}

events.on("playerJoin", function(p)
  local t = words[p.lang] or words.en
  players.tell(p.id, t[1]:format(p.name))
end)

commands.add("online", function(p)
  local t = words[p.lang] or words.en
  local names = {}
  for _, q in ipairs(players.all()) do names[#names + 1] = q.name end
  players.tell(p.id, t[2]:format(#names, table.concat(names, ", ")))
end)
