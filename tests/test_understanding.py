"""Understanding audit: 120+ everyday phrases must reach the right handler (no AI involved).

Add a line whenever Zukko misunderstands something in real life — it stays fixed."""

import pytest

from zukko import intents, meeting, planner, power, routines, studio, telegram
from zukko.context import parse_followup


def route(text):
    if meeting.parse(text):
        return "meeting"
    if parse_followup(text):
        return "followup"
    if routines.parse_shortcut(text) or routines.parse_routine(text):
        return "routine"
    if power.parse_arrange(text):
        return "arrange"
    if planner.parse(text):
        return "planner:" + planner.parse(text)[0]
    if telegram.parse(text):
        return "telegram"
    if studio.parse(text):
        return "studio:" + studio.parse(text)["kind"]
    return intents.parse(text).name


CASES = [
 # time / date
 ("soat nechi", "time"), ("soat necha bo'ldi", "time"), ("hozir soat nechchi", "time"), ("vaqt qancha", "time"),
 ("what time is it", "time"), ("bugun nechanchi sana", "date"), ("bugun qaysi kun", "date"), ("what's the date today", "date"),
 # weather
 ("ob-havo qanday", "weather"), ("havo qanday bugun", "weather"), ("tashqarida sovuqmi", "weather"), ("ertaga yomg'ir yog'adimi", "weather"),
 ("toshkentda ob havo", "weather"), ("what's the weather like", "weather"), ("will it rain tomorrow", "weather"),
 # apps
 ("spotifyni och", "open_app"), ("telegramni ochib ber", "open_app"), ("chromeni ishga tushir", "open_app"),
 ("vatsapni och", "open_app"), ("wordni och", "open_app"), ("kalkulyatorni och", "open_app"), ("open spotify", "open_app"),
 ("launch chrome", "open_app"), ("telegramni yop", "quit_app"), ("spotifyni yop", "quit_app"),
 # youtube / search
 ("youtubeda yulduz usmonova qo'shiqlarini qo'y", "youtube"), ("youtubeni och", "open_url"), ("youtube'da mushuklar videosini top", "youtube"),
 ("googleda toshkent metro qidir", "search"), ("google'da shuni och", "search"), ("internetdan python darslarini qidir", "web_search"),
 ("search for cheap flights to istanbul", "search"), ("play lofi music on youtube", "youtube"),
 # volume / media
 ("ovozni balandlat", "volume"), ("ovozni pasaytir", "volume"), ("ovozni o'chir", "volume"), ("ovozni 50 ga qo'y", "set_volume"),
 ("sal balandroq", "volume"), ("turn the volume up", "volume"), ("mute", "volume"), ("musiqani to'xtat", "media"),
 ("keyingi qo'shiq", "media"), ("oldingi qo'shiqqa qayt", "media"), ("pause the music", "media"), ("next song", "media"),
 # timers / reminders
 ("5 daqiqaga taymer qo'y", "timer"), ("10 minutga taymer", "timer"), ("bir soatdan keyin eslat", "timer"),
 ("soat 18:30 da dorini eslat", "remind_at"), ("ertaga soat 9 da onamga qo'ng'iroq qilishni eslat", "remind_at"),
 ("set a timer for 10 minutes", "timer"), ("remind me at 7pm to call mom", "remind_at"),
 # notes
 ("non olishni eslab qol", "note_add"), ("eslatma yoz sut olish", "note_add"), ("eslatmalarimni o'qi", "notes_read"),
 ("take a note buy bread", "note_add"), ("read my notes", "notes_read"),
 # system
 ("ekranni qulfla", "lock"), ("kompyuterni o'chir", "shutdown"), ("kompyuterni qayta yoq", "restart"), ("skrinshot ol", "screenshot"),
 ("batareya qancha", "battery"), ("zaryad qancha qoldi", "battery"), ("ekranda nima bor", "screen_look"),
 ("yorqinlikni oshir", "brightness"), ("ekranni yorqinroq qil", "brightness"), ("take a screenshot", "screenshot"),
 ("lock the screen", "lock"), ("how much battery is left", "battery"), ("ish stolini ko'rsat", "show_desktop"),
 # files
 ("yuklamalarda nima bor", "list_folder"), ("yuklamalar papkasini och", "open_folder"), ("hujjatlarni och", "open_folder"),
 ("oxirgi fayllarni ko'rsat", "recent_files"), ("rezyume faylini top", "find_file"), ("open downloads", "open_folder"),
 ("yangi papka yarat loyiha", "create_folder"),
 # misc
 ("latifa ayt", "joke"), ("hazil qil", "joke"), ("tell me a joke", "joke"), ("salom", "greet"), ("rahmat", "thanks"),
 ("qalaysan", "how_are_you"), ("sen kimsan", "who"), ("nima qila olasan", "help"), ("dollar kursi qancha", "currency"),
 ("namoz vaqtlari", "prayer_times"), ("bomdod qachon", "prayer_times"), ("25 ni 4 ga ko'paytir", "calc"), ("12 plus 30", "calc"),
 ("what is 15 percent of 200", "calc"), ("tanga tashla", "coin"), ("kubik tashla", "dice"), ("parol yarat", "password"),
 ("salomni inglizchaga tarjima qil", "translate"), ("how do you say thank you in uzbek", "translate"), ("Amir Temur haqida", "wikipedia"),
 ("kamera rejimini yoq", "vision"), ("yangilanish bormi", "check_update"), ("sozlamalarni och", "open_settings"),
 ("internet tezligini tekshir", "system_status"), ("xotira qancha bo'sh", "system_status"), ("ip manzilim", "ip_address"),
 ("tinch", "stop"), ("jim bo'l", "stop"), ("bas", "stop"), ("stop", "stop"), ("uxla", "sleep_assistant"),
 ("xaritada chorsu bozorini ko'rsat", "maps"), ("ertalabki brifing", "briefing"), ("kun xulosasi", "briefing"),
 # planner / studio / telegram / meeting
 ("bugungi rejam", "planner:today"), ("bugun nima ishlarim bor", "planner:today"), ("ertaga soat 3 da Ali bilan uchrashuv qo'sh", "planner:add_event"),
 ("vazifa qo'sh: hisobot", "planner:add_task"), ("vazifalarim", "planner:tasks"), ("15 kunlik IELTS reja tuz", "studio:plan"),
 ("ekologiya haqida insho yoz", "studio:essay"), ("Aliga yoz: kechikaman", "telegram"), ("yangi xabarlar bormi", "telegram"),
 ("uchrashuvni yozib ol", "meeting"), ("birinchisini och", "followup"),
 # misheard
 ("gül gül aç", "open_url"), ("gugulni och", "open_url"), ("yu tubni och", "open_url"), ("spotifay och", "open_app"),
 ("teligramni och", "open_app"), ("telegram ochi", "open_app"), ("ovozni balantlat", "volume"),
]

# Apps are looked up among the installed ones, so on a test machine they may be "open_unknown";
# "keyingi qo'shiq" is the next result when a list was just shown (follow-up), else the next track.
OK_TOO = {"open_app": {"open_unknown"}, "media": {"followup"}}


@pytest.mark.parametrize("text,want", CASES)
def test_understands(text, want):
    got = route(text)
    assert got == want or got in OK_TOO.get(want, set()), "%r → %s (want %s)" % (text, got, want)
