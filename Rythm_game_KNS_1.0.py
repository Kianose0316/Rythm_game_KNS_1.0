import pygame, os
from pygame import KEYDOWN, K_d, K_ESCAPE

base_dir = os.path.dirname(os.path.abspath(__file__))
music_path = os.path.join(base_dir, '013.wav')
sheet_data_path = os.path.join(base_dir, "013_sheet_data.txt")

#相關變數設定&遊戲初始化
FPS = 60 #FPS
WHITE, BLACK = (255, 255, 255), (0, 0, 0) #顏色設定
WARMUP_TIME = 2       #遊戲開局的視覺準備時間(s)
PERFECT_RANGE = 0.08  #Perfect判定區間(s)
GREAT_RANGE = 0.12    #Great判定區間(s)
GOOD_RANGE = 0.16     #Good判定區間(s)

speed = 0.9           #下落速度
auto = 0              #auto開啟與否
audio_offset = 0.01   #音樂延遲(s)

combo = max_combo = perfect = great = good = miss = 0 #判定相關資料
combo_display_size = 50 #Combo顯示字體大小
result = None #結果

pygame.init()
pygame.mixer.init()

screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN) #展開全螢幕
WIDTH, HEIGHT = pygame.display.get_surface().get_size() #讀取全螢幕長寬
pygame.display.set_caption('Rhythm Game') #名字就叫做Rhythm Game

clock = pygame.time.Clock()

music_file = music_path #音樂路徑
pygame.mixer.music.load(music_file)
pygame.mixer.music.set_volume(0.1) #音量，max() = 1
MUSIC_END_EVENT = pygame.USEREVENT + 1
pygame.mixer.music.set_endevent(MUSIC_END_EVENT)

font_name = pygame.font.match_font('arial') #字形

def draw_lines(surface): #起始軌道及判定線繪製
    lineAxis = WIDTH/2 #對稱軸
    axisD = 40 #對稱距離
    #軌道(垂直線)
    pygame.draw.line(surface, WHITE, (lineAxis + axisD, 0), (lineAxis + axisD, HEIGHT), 4)
    pygame.draw.line(surface, WHITE, (lineAxis - axisD, 0), (lineAxis - axisD, HEIGHT), 4)
    #判定線(水平線)
    pygame.draw.line(surface, WHITE, (lineAxis - axisD, 618), (lineAxis + axisD, 618), 4)
    pygame.draw.line(surface, WHITE, (lineAxis - axisD, 648), (lineAxis + axisD, 648), 4)

def draw_text(surf, text, size, x, y, spot): #繪製文字(繪製表面, 文字, 文字大小, x座標, y座標, 對齊點)
    font = pygame.font.Font(font_name, size)
    text_surface = font.render(text, True, WHITE) #變成帶有文字的圖片，True是要反鋸齒
    text_rect = text_surface.get_rect()
    if spot == 'cc':
        text_rect.centerx = x
        text_rect.centery = y
    elif spot == 'lc':
        text_rect.left = x
        text_rect.centery = y
    elif spot == 'rc':
        text_rect.right = x
        text_rect.centery = y

    surf.blit(text_surface, text_rect) #貼上圖片(顯示文字)

def show_display_combo(): #遊戲中combo顯示外觀
    global combo_display_size

    if combo > 0:
        if combo_display_size > 50: 
            combo_display_size = max(50, combo_display_size - 3)
                
        draw_text(screen, 'COMBO', 25, 1000, (HEIGHT/2 - 40), 'cc')
        draw_text(screen, f'{combo}', int(combo_display_size), 1000, HEIGHT / 2, 'cc')

def judge_result(): #整體遊戲評價判定
    global result
    full = len(sheet_data)

    if auto == 0:
        if perfect == full:
            result = 'ALL PERFECT!!'
        elif max_combo == full:
            result = 'FULL COMBO!'
        elif miss != full:
            result = 'CLEAR'
        else:
            result = 'FAILED'
    else:
        result = 'CLEAR'

def show_result(): #顯示結果
    x, perfect_y, interval = 700, 75, 35
    
    draw_text(screen, f'Perfect : {perfect}', 25, x, HEIGHT/4 + perfect_y, 'lc')
    draw_text(screen, f'Great : {great}', 25, x, HEIGHT/4 + perfect_y + interval, 'lc')
    draw_text(screen, f'Good : {good}', 25, x, HEIGHT/4 + perfect_y + 2*interval, 'lc')
    draw_text(screen, f'Miss : {miss}', 25, x, HEIGHT/4 + perfect_y + 3*interval, 'lc')
    if auto == 1:
        draw_text(screen, '[AUTO]', 25, x, HEIGHT/4 + perfect_y + 4*interval, 'lc')
    draw_text(screen, f'Max_combo : {max_combo}', 25, x, HEIGHT/4 + perfect_y + 5*interval, 'lc')

#音符類別 *note的auto也寫在這裡
class Note(pygame.sprite.Sprite):
    def __init__(self, target_time, track):
        super().__init__()
        self.target_time = target_time #理論按下時間
        self.word = track #鍵
        self.move_time = speed  #掉落時間
        
        self.image = pygame.Surface((76, 26))
        self.image.fill((34, 145, 255))
        self.rect = self.image.get_rect()
        self.rect.centerx = WIDTH/2 #設定x座標
        self.rect.y = -50 #設定y座標

    def update(self, current_time): #根據音樂時間計算精確位置
        global combo , miss, max_combo, auto #全域變數

        time_passed = current_time - (self.target_time - self.move_time)
        progress = time_passed / self.move_time #計算已下落時間和理論下落時間之比值
        self.rect.y = progress * 633 #利用比值計算當前y座標(以判定線中心為據)
        
        #掉出螢幕下方就刪除
        if auto == 0: #非auto模式
            if self.rect.y > HEIGHT:
                self.kill()
                combo = 0
                miss += 1

        if auto == 1: #為auto模式
            if self.rect.y >= 633:
                self.kill()
                combo += 1
                max_combo = combo

                global combo_display_size
                combo_display_size = 65 #瞬間變大(彈跳效果)

##############################################################################################################################################
#資料準備
all_sprites = pygame.sprite.Group()
sheet_data = []

#讀取譜面
try:
    with open(sheet_data_path, 'r', encoding='utf-8') as f:
        for line in f:
            if ' - ' in line:
                t, w = line.split(' - ')
                sheet_data.append({'time': float(t), 'track': w.strip()})
    sheet_data.sort(key=lambda x: x['time']) #按時間排序資料
except FileNotFoundError:
    print('找不到譜面檔案，請確認檔案路徑')

pointer = 0
start_ticks = pygame.time.get_ticks()

music_started = False

game_active = True #整體遊戲運行
#主遊戲迴圈
main_game_running = True
while main_game_running:
    clock.tick(FPS)
    visual_time = (pygame.time.get_ticks() - start_ticks) / 1000.0 - WARMUP_TIME #視覺時間(控制譜面)
    
    if not music_started and visual_time >= 0: #控制音樂開始與否
        try:
            pygame.mixer.music.play()
        except:
            pass
        music_started = True
    
    current_time = visual_time - audio_offset #音樂與判定時間(控制音樂及判定)
    
    #控制音符生成 (使用 visual_time 進行判斷)
    if pointer < len(sheet_data):
        if visual_time >= (sheet_data[pointer]['time'] - speed):
            new_note = Note(sheet_data[pointer]['time'], sheet_data[pointer]['track'])
            all_sprites.add(new_note)
            pointer += 1

    #事件偵測
    for e in pygame.event.get():
        if e.type == MUSIC_END_EVENT:
            main_game_running = False
        elif e.type == KEYDOWN: #若鍵盤按下
            if e.key == K_ESCAPE:
                main_game_running = game_active = False
                pygame.mixer.music.pause()
            if e.key == K_d and auto == 0: #按下D鍵
                valid_notes = []

                for n in all_sprites: 
                    if abs(current_time - n.target_time) <= GOOD_RANGE: #是否位於判定有效區間
                        valid_notes.append(n)

                if len(valid_notes) > 0:
                    target_note = min(valid_notes, key=lambda x: abs(current_time - x.target_time))
                    tidif = current_time - target_note.target_time
                    target_note.kill()
                    if abs(tidif) < PERFECT_RANGE: #Perfect判定
                        combo += 1
                        perfect += 1
                    elif PERFECT_RANGE < abs(tidif) <= GREAT_RANGE: #Great判定
                        combo += 1
                        great += 1
                    else: #Good
                        combo = 0
                        good += 1

                    combo_display_size = 65 #瞬間變大(彈跳效果)

                    if combo >= max_combo:
                        max_combo = combo

    all_sprites.update(current_time) #更新資料

    screen.fill(0)       #更新黑底
    draw_lines(screen)       #繪製判定線
    show_display_combo()
    all_sprites.draw(screen) #畫出所有note
    pygame.display.update()  #更新顯示

#清除以及過渡期間計算工作
screen.fill(BLACK)
pygame.display.update()

judge_result()

#結果顯示           
result_running = game_active
while result_running:
    clock.tick(FPS)

    for e in pygame.event.get():
        if e.type == KEYDOWN:
            if e.key ==  K_ESCAPE: #如果按關閉視窗，則關閉視窗
                result_running = game_active = False 

    draw_text(screen, f'{result}', 100, WIDTH/2, HEIGHT/4, 'cc')

    show_result()

    pygame.display.update()

pygame.quit()