import math
import random
import pygame

# 初始化
pygame.init()
WIDTH, HEIGHT = 1400, 900
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("硬核现代海空战全功能策略沙盘 (Full Simulation)")

# 军事风色彩定义
BG_COLOR = (8, 15, 25)
GRID_COLOR = (25, 45, 65)
BLUE_TEAM = (0, 150, 255)
RED_TEAM = (255, 50, 50)
WHITE = (240, 240, 240)
YELLOW = (255, 220, 0)
CYAN = (0, 255, 200)
ORANGE = (255, 140, 0)

clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 18)
font_large = pygame.font.SysFont(None, 24)

class Entity:
    def __init__(self, x, y, team):
        self.x = x
        self.y = y
        self.team = team
        self.alive = True

class Warship(Entity):
    def __init__(self, name, x, y, team, ship_type="DDG"):
        super().__init__(x, y, team)
        self.name = name
        self.type = ship_type  # 'CVN'航母, 'DDG'驱逐舰
        self.hp = 200 if ship_type == 'CVN' else 100
        self.max_hp = self.hp
        self.speed = 1.2 if ship_type == 'CVN' else 1.8
        self.radar_range = 350 if ship_type == 'CVN' else 250
        self.missile_ammo = 16 if ship_type == 'DDG' else 4
        self.ciws_ammo = 100  # 近防炮拦截弹药
        self.cooldown = 0
        self.target_x = x
        self.target_y = y

    def update(self):
        # 航向移动逻辑
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        dist = math.hypot(dx, dy)
        if dist > 2:
            self.x += (dx / dist) * self.speed
            self.y += (dy / dist) * self.speed

    def draw(self, surface):
        color = BLUE_TEAM if self.team == 'blue' else RED_TEAM
        # 绘制雷达警戒圈
        pygame.draw.circle(surface, color, (int(self.x), int(self.y)), self.radar_range, 1)
        # 绘制舰船图标
        size = 14 if self.type == 'CVN' else 10
        pygame.draw.rect(surface, color, (int(self.x) - size, int(self.y) - size//2, size*2, size))
        # 状态UI
        txt = font.render(f"{self.name} [HP:{int(self.hp)}] [M:{self.missile_ammo}]", True, WHITE)
        surface.blit(txt, (int(self.x) - 35, int(self.y) + 10))

class Aircraft(Entity):
    def __init__(self, x, y, team):
        super().__init__(x, y, team)
        self.fuel = 800  # 航程限制
        self.speed = 3.5
        self.target_x = x
        self.target_y = y
        self.has_missile = True

    def update(self):
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        dist = math.hypot(dx, dy)
        if dist > 3:
            self.x += (dx / dist) * self.speed
            self.y += (dy / dist) * self.speed
        self.fuel -= 1

    def draw(self, surface):
        color = BLUE_TEAM if self.team == 'blue' else RED_TEAM
        pygame.draw.circle(surface, YELLOW, (int(self.x), int(self.y)), 4)

class Missile(Entity):
    def __init__(self, x, y, target_entity, team, missile_type="anti-ship"):
        super().__init__(x, y, team)
        self.target = target_entity
        self.type = missile_type  # 'anti-ship'反舰, 'SAM'防空
        self.speed = 6.0 if missile_type == "anti-ship" else 7.5
        self.fuel = 400

    def update(self):
        if self.target and self.target.alive:
            angle = math.atan2(self.target.y - self.y, self.target.x - self.x)
            self.x += math.cos(angle) * self.speed
            self.y += math.sin(angle) * self.speed
        self.fuel -= 1
        if self.fuel <= 0:
            self.alive = False

    def draw(self, surface):
        color = CYAN if self.type == "anti-ship" else ORANGE
        pygame.draw.circle(surface, color, (int(self.x), int(self.y)), 2)

# 初始化战场双方编队
blue_fleet = [
    Warship("USS Nimitz (CVN)", 200, 300, 'blue', 'CVN'),
    Warship("USS Arleigh (DDG)", 150, 450, 'blue', 'DDG'),
    Warship("USS Spruance (DDG)", 150, 200, 'blue', 'DDG')
]
red_fleet = [
    Warship("Kirov (CGN)", 1200, 350, 'red', 'CVN'),
    Warship("Sovremenny (DDG)", 1250, 500, 'red', 'DDG'),
    Warship("Udaloy (DDG)", 1250, 200, 'red', 'DDG')
]

aircrafts = []
missiles = []
selected_ship = blue_fleet[0]
game_time = 0

# 主循环
running = True
while running:
    game_time += 1
    screen.fill(BG_COLOR)

    # 1. 绘制世界沙盘经纬网格
    for x in range(0, WIDTH, 100):
        pygame.draw.line(screen, GRID_COLOR, (x, 0), (x, HEIGHT))
    for y in range(0, HEIGHT, 100):
        pygame.draw.line(screen, GRID_COLOR, (0, y), (WIDTH, y))

    # 事件处理
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = pygame.mouse.get_pos()
            if event.button == 1:  # 左键选择己方军舰
                for ship in blue_fleet:
                    if ship.alive and math.hypot(ship.x - mx, ship.y - my) < 20:
                        selected_ship = ship
            elif event.button == 3:  # 右键下达移动或攻击指令
                if selected_ship and selected_ship.alive:
                    target_enemy = None
                    for enemy in red_fleet:
                        if enemy.alive and math.hypot(enemy.x - mx, enemy.y - my) < 25:
                            target_enemy = enemy
                            break
                    
                    if target_enemy and selected_ship.missile_ammo > 0:
                        missiles.append(Missile(selected_ship.x, selected_ship.y, target_enemy, 'blue', "anti-ship"))
                        selected_ship.missile_ammo -= 1
                    else:
                        selected_ship.target_x = mx
                        selected_ship.target_y = my

    # 2. 自动化AI与逻辑更新
    for ship in blue_fleet:
        if ship.alive and ship.type == 'CVN' and game_time % 300 == 0:
            aircrafts.append(Aircraft(ship.x, ship.y, 'blue'))

    for r_ship in red_fleet:
        if r_ship.alive:
            r_ship.update()
            r_ship.cooldown += 1
            if r_ship.cooldown > 150:
                active_blues = [b for b in blue_fleet if b.alive]
                if active_blues:
                    target = random.choice(active_blues)
                    if math.hypot(r_ship.x - target.x, r_ship.y - target.y) < r_ship.radar_range and r_ship.missile_ammo > 0:
                        missiles.append(Missile(r_ship.x, r_ship.y, target, 'red', "anti-ship"))
                        r_ship.missile_ammo -= 1
                        r_ship.cooldown = 0
        else:
            r_ship.alive = False

    for b_ship in blue_fleet:
        if b_ship.alive:
            b_ship.update()

    for ac in aircrafts[:]:
        ac.update()
        if ac.fuel <= 0:
            aircrafts.remove(ac)

    # 3. 导弹与防空拦截物理判定
    for m in missiles[:]:
        m.update()
        if not m.alive:
            if m in missiles: missiles.remove(m)
            continue

        target = m.target
        if target and target.alive and math.hypot(m.x - target.x, m.y - target.y) < 15:
            if target.ciws_ammo > 0 and random.random() < 0.3:
                target.ciws_ammo -= 10
                missiles.remove(m)
            else:
                damage = 40 if m.type == "anti-ship" else 20
                target.hp -= damage
                if target.hp <= 0:
                    target.alive = False
                missiles.remove(m)

    # 4. 绘制所有实体
    for ship in blue_fleet:
        if ship.alive: ship.draw(screen)
    for ship in red_fleet:
        if ship.alive: ship.draw(screen)
    for ac in aircrafts:
        ac.draw(screen)
    for m in missiles:
        m.draw(screen)

    # 5. 顶部战术态势HUD面板
    hud_text = font_large.render(
        f"Selected: {selected_ship.name if selected_ship and selected_ship.alive else 'None'} | "
        f"Left-Click: Select Ship | Right-Click Enemy: Launch Missile | Right-Click Water: Move", 
        True, WHITE
    )
    screen.blit(hud_text, (20, 20))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
