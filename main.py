import pygame
import asyncio
import math
import io
import random
import sys
import heapq
from urllib.request import urlopen


async def main():
    global grid, stack, current, generating
    global player, cat1, cat2, witch
    global score, dot_count, ticks, last_generation
    global GAME_OVER, GAME_WON, debug

    pygame.init()

    pygame.mixer.init()

    pygame.mixer.music.load("assets/background.ogg")

    pygame.mixer.music.set_volume(0.1)
    pygame.mixer.music.play(-1)


    state_font = pygame.font.SysFont(None, 22)

    # Colors
    COLOR_BG = (22, 22, 29)         # Dark slate blue
    COLOR_WALL = (145, 150, 163)     # Muted silver gray
    COLOR_PLAYER = (52, 152, 219)    # Bright blue
    COLOR_VISITED = (44, 62, 80)     # Dark accent for carved rooms during generation
    COLOR_CURRENT = (241, 196, 15)   # Gold marker for the generation head

    SCREEN_WIDTH = 800
    SCREEN_HEIGHT = 800
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Sprite URL Loader")
    clock = pygame.time.Clock()

    FPS = 60
    GRID_SIZE = 10
    CELL_SIZE = SCREEN_WIDTH // GRID_SIZE

    WHITE = (255, 255, 255)
    PURPLE = (177, 156, 217)
    GAME_OVER = False
    GAME_WON = False

    catpatrol = pygame.image.load('assets/patrolcat.png').convert_alpha()
    catpatrol = pygame.transform.scale_by(catpatrol, (3))
    catattack = pygame.image.load('assets/attackcat.png').convert_alpha()
    catattack = pygame.transform.scale_by(catattack, (3))
    witchimage = pygame.image.load('assets/witch.png').convert_alpha()
    witchimage = pygame.transform.scale_by(witchimage, (3))
    playerimage = pygame.image.load('assets/mouse.png').convert_alpha()
    playerimage = pygame.transform.scale_by(playerimage, (2))
    player_reverse_image = pygame.transform.flip(playerimage, True, False)

    bg_image = pygame.image.load("assets/backgroundimage.png").convert()
    bg_image = pygame.transform.scale(bg_image, (1200, 400))


    class Cell:
        def __init__(self, x, y):
            self.x = x
            self.y = y
            # Walls ordered: [Top, Right, Bottom, Left]
            self.walls = [True, True, True, True]
            self.visited = False

        def draw(self, surface, is_generating=False):
            """Draws the background cell area and its walls."""
            x_pix = self.x * CELL_SIZE
            y_pix = self.y * CELL_SIZE

            if is_generating and self.visited:
                pygame.draw.rect(surface, COLOR_VISITED, (x_pix, y_pix, CELL_SIZE, CELL_SIZE))

            if self.walls[0]: # Top
                pygame.draw.line(surface, COLOR_WALL, (x_pix, y_pix), (x_pix + CELL_SIZE, y_pix), 2)
            if self.walls[1]: # Right
                pygame.draw.line(surface, COLOR_WALL, (x_pix + CELL_SIZE, y_pix), (x_pix + CELL_SIZE, y_pix + CELL_SIZE), 2)
            if self.walls[2]: # Bottom
                pygame.draw.line(surface, COLOR_WALL, (x_pix + CELL_SIZE, y_pix + CELL_SIZE), (x_pix, y_pix + CELL_SIZE), 2)
            if self.walls[3]: # Left
                pygame.draw.line(surface, COLOR_WALL, (x_pix, y_pix + CELL_SIZE), (x_pix, y_pix), 2)


    def get_neighbors(cell, grid):
        neighbors = []
        directions = [(0, -1), (1, 0), (0, 1), (-1, 0)]

        for dx, dy in directions:
            nx, ny = cell.x + dx, cell.y + dy
            if 0 <= nx < GRID_SIZE and 0 <= ny < GRID_SIZE:
                neighbor = grid[ny][nx]
                if not neighbor.visited:
                    neighbors.append(neighbor)
        return neighbors


    def remove_walls(current, next_cell):
        dx = current.x - next_cell.x
        dy = current.y - next_cell.y

        if dx == -1:
            current.walls[1] = False
            next_cell.walls[3] = False
        elif dx == 1:
            current.walls[3] = False
            next_cell.walls[1] = False

        if dy == -1:
            current.walls[2] = False
            next_cell.walls[0] = False
        elif dy == 1:
            current.walls[0] = False
            next_cell.walls[2] = False


    def reset_generation_state():
        grid = [[Cell(x, y) for x in range(GRID_SIZE)] for y in range(GRID_SIZE)]
        stack = []
        current = grid[0][0]
        current.visited = True
        generating = True
        return grid, stack, current, generating


    def generate_maze_instant():
        grid, stack, current, generating = reset_generation_state()

        while generating:
            neighbors = get_neighbors(current, grid)

            if neighbors:
                next_cell = random.choice(neighbors)
                stack.append(current)
                remove_walls(current, next_cell)
                next_cell.visited = True
                current = next_cell
            elif stack:
                current = stack.pop()
            else:
                generating = False

        return grid, stack, current, generating


    def astar(maze, current, target):
        start = tuple(current)
        goal = tuple(target)

        if start == goal:
            return [start]

        def heuristic(a, b):
            return abs(a[0] - b[0]) + abs(a[1] - b[1])

        frontier = []
        heapq.heappush(frontier, (0, start))
        came_from = {start: None}
        cost_so_far = {start: 0}

        moves = [
            (0, -1, 0),
            (1, 0, 1),
            (0, 1, 2),
            (-1, 0, 3),
        ]

        while frontier:
            _, node = heapq.heappop(frontier)

            if node == goal:
                break

            cx, cy = node
            cell = maze[cy][cx]

            for dx, dy, wall_idx in moves:
                if cell.walls[wall_idx]:
                    continue

                next_node = (cx + dx, cy + dy)
                nx, ny = next_node

                if 0 <= nx < GRID_SIZE and 0 <= ny < GRID_SIZE:
                    new_cost = cost_so_far[node] + 1

                    if next_node not in cost_so_far or new_cost < cost_so_far[next_node]:
                        cost_so_far[next_node] = new_cost
                        priority = new_cost + heuristic(goal, next_node)
                        heapq.heappush(frontier, (priority, next_node))
                        came_from[next_node] = node

        if goal not in came_from:
            return []

        path = []
        curr = goal

        while curr is not None:
            path.append(curr)
            curr = came_from[curr]

        path.reverse()
        return path


    class Cat:
        def __init__(self, x, y, vx, vy, state, dot, hitbox):
            self.position = pygame.math.Vector2(x, y)
            self.velocity = pygame.math.Vector2(vx, vy)
            self.state = state
            self.image = catpatrol
            self.dot = dot
            self.channel = None

            hb_width = int(self.image.get_width() * 0.8)
            hb_height = int(self.image.get_height() * 0.8)

            self.hitbox = pygame.Rect(x, y, hb_width, hb_height)
            self.path = None
            self.path_index = 1
            self.step_cooldown = 0.0
            self.step_delay = 0.5

        def step(self, dx, dy, grid):
            col = int(self.position.x // CELL_SIZE)
            row = int(self.position.y // CELL_SIZE)

            if 0 <= col < GRID_SIZE and 0 <= row < GRID_SIZE:
                cell = grid[row][col]

                if dy < 0 and cell.walls[0]:
                    return False
                if dx > 0 and cell.walls[1]:
                    return False
                if dy > 0 and cell.walls[2]:
                    return False
                if dx < 0 and cell.walls[3]:
                    return False

            new_x = self.position.x + dx * CELL_SIZE
            new_y = self.position.y + dy * CELL_SIZE

            if 0 <= new_x < SCREEN_WIDTH and 0 <= new_y < SCREEN_HEIGHT:
                self.position.x = new_x
                self.position.y = new_y
                return True

            return False

        def move(self, dt):
            if generating:
                return

            self.step_cooldown -= dt
            if self.step_cooldown > 0:
                return

            start_col = round(self.position.x / CELL_SIZE)
            start_row = round(self.position.y / CELL_SIZE)
            start_cell = (start_col, start_row)

            target_col = int(player.x // CELL_SIZE)
            target_row = int(player.y // CELL_SIZE)
            target_cell = (target_col, target_row)

            self.path = astar(grid, start_cell, target_cell)
            self.path_index = 1

            if not self.path or self.path_index >= len(self.path):
                return

            next_col, next_row = self.path[self.path_index]
            dx = next_col - start_col
            dy = next_row - start_row

            if self.step(dx, dy, grid):
                self.path_index += 1
                self.step_cooldown = self.step_delay

        def update(self, dt=1.0 / 60.0):
            self.move(dt)

            player_pos = (player.x, player.y)
            distance = self.position.distance_to(player_pos)

            if distance < 300:
                self.state = "ATTACK"
                self.image = catattack
            else:
                self.state = "PATROL"
                self.image = catpatrol

            hb_width = self.hitbox.width
            hb_height = self.hitbox.height
            offset_x = (self.image.get_width() - hb_width) // 2
            offset_y = (self.image.get_height() - hb_height) // 2
            self.hitbox.topleft = (int(self.position.x + offset_x), int(self.position.y + offset_y))

        def draw(self, surface):
            surface.blit(self.image, (int(self.position.x), int(self.position.y)))

        def draw_state_box(self, surface):
            label_surf = state_font.render(self.state, True, WHITE)
            pad_x, pad_y = 6, 3
            box_w = label_surf.get_width() + pad_x * 2
            box_h = label_surf.get_height() + pad_y * 2

            center_x = int(self.position.x + self.image.get_width() / 2)
            box_x = center_x - box_w // 2
            box_y = int(self.position.y) - box_h - 4

            if box_y < 2:
                box_y = int(self.position.y) + self.image.get_height() + 4

            bg_color = (180, 40, 40) if self.state == "ATTACK" else (45, 55, 72)
            box_rect = pygame.Rect(box_x, box_y, box_w, box_h)

            pygame.draw.rect(surface, bg_color, box_rect, border_radius=4)
            pygame.draw.rect(surface, WHITE, box_rect, 1, border_radius=4)
            surface.blit(label_surf, (box_x + pad_x, box_y + pad_y))



    class Witch:
        def __init__(self, x, y, vx, vy, dot, hitbox):
            self.position = pygame.math.Vector2(x, y)
            self.velocity = pygame.math.Vector2(vx, vy)
            self.image = witchimage
            self.dot = dot
            self.path = None
            self.path_index = 1

            hb_width = int(self.image.get_width() * 0.8)
            hb_height = int(self.image.get_height() * 0.8)
            self.hitbox = pygame.Rect(x, y, hb_width, hb_height)

            self.reversed = False

            self.speed = 7

        def move(self, dt):
            if generating:
                return

            # Calculate a new A* path when needed
            if self.path is None:
                start_col = round(self.position.x / CELL_SIZE)
                start_row = round(self.position.y / CELL_SIZE)

                start_cell = (start_col, start_row)

                if self.reversed:
                    target_cell = (0, 0)
                else:
                    target_cell = (GRID_SIZE - 1, GRID_SIZE - 1)

                self.path = astar(grid, start_cell, target_cell)
                self.path_index = 1

            if not self.path:
                return

            # Reached the destination: switch directions
            if self.path_index >= len(self.path):
                self.reversed = not self.reversed
                self.path = None
                return

            # Get the next cell in the path
            col = self.path[self.path_index][0] * CELL_SIZE
            row = self.path[self.path_index][1] * CELL_SIZE

            dx = col - self.position.x
            dy = row - self.position.y

            step = self.speed * dt * 60

            self.velocity = pygame.math.Vector2(0, 0)

            if abs(dx) > step:
                self.velocity.x = self.speed if dx > 0 else -self.speed

            elif abs(dy) > step:
                self.velocity.y = self.speed if dy > 0 else -self.speed

            else:
                self.position.x = col
                self.position.y = row
                self.path_index += 1

            self.position += self.velocity * dt * 60

        def update(self, dt=1.0 / 60.0):
            self.move(dt)

            hb_width = self.hitbox.width
            hb_height = self.hitbox.height
            offset_x = (self.image.get_width() - hb_width) // 2
            offset_y = (self.image.get_height() - hb_height) // 2
            self.hitbox.topleft = (int(self.position.x + offset_x), int(self.position.y + offset_y))

        def draw(self, surface):
            surface.blit(self.image, (int(self.position.x), int(self.position.y)))


    witch = Witch(5+CELL_SIZE, 5+CELL_SIZE, 0, 0, 0, 0)


    class Player:
        def __init__(self, x, y):
            self.x = x
            self.y = y
            self.radius = CELL_SIZE // 3
            self.speed = 3
            self.direction = pygame.math.Vector2(0, 0)
            self.next_direction = pygame.math.Vector2(0, 0)
            self.angle = 0
            self.channel = None

            self.image = playerimage
            self.hitbox = pygame.Rect(self.x, self.y, self.radius * 2, self.radius * 2)

        def step(self, dx, dy, grid):
            col = int(self.x // CELL_SIZE)
            row = int(self.y // CELL_SIZE)

            if 0 <= col < GRID_SIZE and 0 <= row < GRID_SIZE:
                cell = grid[row][col]

                if dy < 0 and cell.walls[0]:
                    return
                if dx > 0 and cell.walls[1]:
                    return
                if dy > 0 and cell.walls[2]:
                    return
                if dx < 0 and cell.walls[3]:
                    return

            new_x = self.x + dx * CELL_SIZE
            new_y = self.y + dy * CELL_SIZE

            if 0 <= new_x < SCREEN_WIDTH and 0 <= new_y < SCREEN_HEIGHT:
                self.x = new_x
                self.y = new_y

                if dx < 0:
                    self.image = playerimage
                elif dx > 0:
                    self.image = player_reverse_image

        def update(self):

            hb_width = self.hitbox.width
            hb_height = self.hitbox.height
            offset_x = (self.image.get_width() - hb_width) // 2
            offset_y = (self.image.get_height() - hb_height) // 2
            self.hitbox.topleft = (int(self.x + offset_x), int(self.y + offset_y))

        def draw(self, surface):
            surface.blit(self.image, (int(self.x), int(self.y)))


    player = Player(12, 12)

    cat1 = Cat(5, 795 - catpatrol.get_height(), 0, 0, "PATROL", 0, 0)
    cat2 = Cat(795 - catpatrol.get_width(), 5, 0, 0, "PATROL", 0, 0)

    score = 0

    ticks = pygame.time.get_ticks()
    title_font = pygame.font.SysFont(None, 72)
    info_font = pygame.font.SysFont(None, 36)


    # Build the maze completely before starting the game loop
    grid, stack, current, generating = generate_maze_instant()

    # Timer for automatic maze regeneration
    last_generation = pygame.time.get_ticks()

    def reset_game():
        global player, cat1, cat2, witch, grid, stack, current, generating
        global score, dot_count, ticks, last_generation, GAME_OVER, GAME_WON

        grid, stack, current, generating = generate_maze_instant()

        player = Player(12, 12)
        cat1 = Cat(5, 795 - catpatrol.get_height(), 0, 0, "PATROL", 0, 0)
        cat2 = Cat(795 - catpatrol.get_width(), 5, 0, 0, "PATROL", 0, 0)
        witch = Witch(5+CELL_SIZE, 5+CELL_SIZE, 0, 0, 0, 0)

        score = 0
        dot_count = 0
        ticks = pygame.time.get_ticks()
        last_generation = ticks
        GAME_OVER = False
        GAME_WON = False

    debug = False

    running = True

    while running:
        dt = clock.tick(60) / 1000.0

        # --- AUTOMATIC MAZE REGENERATION EVERY 5 SECONDS ---
        if pygame.time.get_ticks() - last_generation >= 3000:
            grid, stack, current, generating = generate_maze_instant()
            last_generation = pygame.time.get_ticks()


            witch.path = None
            witch.position.x = round(witch.position.x / CELL_SIZE) * CELL_SIZE
            witch.position.y = round(witch.position.y / CELL_SIZE) * CELL_SIZE
            witch.path_index = 1

        screen.blit(bg_image, (0, 0))
        screen.blit(bg_image, (0, 400))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r and (GAME_OVER or GAME_WON):
                    reset_game()

                if event.key == pygame.K_SPACE:
                    grid, stack, current, generating = generate_maze_instant()
                    player.x, player.y = 0, 0
                    last_generation = pygame.time.get_ticks()

                if event.key == pygame.K_F1:
                    debug = not debug

                if not generating and not GAME_OVER and not GAME_WON:
                    if event.key in (pygame.K_UP, pygame.K_w):
                        player.step(0, -1, grid)
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        player.step(0, 1, grid)
                    elif event.key in (pygame.K_LEFT, pygame.K_a):
                        player.step(-1, 0, grid)
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        player.step(1, 0, grid)

        # --- ANIMATED GENERATION MACHINE ---
        if generating:
            for _ in range(10):
                if not generating:
                    break

                neighbors = get_neighbors(current, grid)

                if neighbors:
                    next_cell = random.choice(neighbors)
                    stack.append(current)
                    remove_walls(current, next_cell)
                    next_cell.visited = True
                    current = next_cell

                elif stack:
                    current = stack.pop()

                else:
                    generating = False

        cat1.draw(screen)
        cat2.draw(screen)
        witch.draw(screen)
        player.draw(screen)

        player.update()
        cat1.update(dt)
        cat2.update(dt)
        witch.update(dt)

        player_col = int(player.x // CELL_SIZE)
        player_row = int(player.y // CELL_SIZE)

        if player_col == GRID_SIZE -1 and player_row == GRID_SIZE-1:
            GAME_WON = True

        if debug:
            pygame.draw.rect(screen, (0, 255, 0), player.hitbox, 2)
            pygame.draw.rect(screen, (255, 0, 0), cat1.hitbox, 2)
            pygame.draw.rect(screen, (255, 0, 0), cat2.hitbox, 2)
            pygame.draw.rect(screen, (255, 255, 0), witch.hitbox, 2)
            cat1.draw_state_box(screen)
            cat2.draw_state_box(screen)

            if witch.path:
                rect_surf = pygame.Surface((CELL_SIZE, CELL_SIZE))
                rect_surf.fill((177, 156, 217))
                rect_surf.set_alpha(110)
                for col, row in witch.path:
                    screen.blit(rect_surf, (col * CELL_SIZE, row * CELL_SIZE))

        pygame.draw.rect(screen, COLOR_CURRENT, (720, 720, 80, 80))

        if cat1.hitbox.colliderect(player.hitbox):
            GAME_OVER = True
        if cat2.hitbox.colliderect(player.hitbox):
            GAME_OVER = True
        if witch.hitbox.colliderect(player.hitbox):
            GAME_OVER = True

        # --- DRAWING SYSTEM ---
        for row in grid:
            for cell in row:
                cell.draw(screen, is_generating=generating)

        if generating:
            pygame.draw.rect(
                screen,
                COLOR_CURRENT,
                (current.x * CELL_SIZE + 3, current.y * CELL_SIZE + 3,
                 CELL_SIZE - 6, CELL_SIZE - 6)
            )

        if not GAME_OVER and not GAME_WON:
            seconds = (pygame.time.get_ticks() - ticks) / 1000
            dog_move = seconds >= 3.0

            player_vector = pygame.math.Vector2(player.x, player.y)

        elif GAME_WON:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.set_alpha(180)
            overlay.fill((0, 0, 0))
            screen.blit(overlay, (0, 0))

            you_win_surf = title_font.render("YOU WIN!", True, PURPLE)
            restart_surf = info_font.render("Press R to Restart", True, WHITE)

            screen.blit(you_win_surf, you_win_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50)))
            screen.blit(restart_surf, restart_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 60)))

        else:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.set_alpha(180)
            overlay.fill((0, 0, 0))
            screen.blit(overlay, (0, 0))

            game_over_surf = title_font.render("YOU LOSE!", True, WHITE)
            restart_surf = info_font.render("Press R to Restart", True, WHITE)

            screen.blit(game_over_surf, game_over_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50)))
            screen.blit(restart_surf, restart_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 60)))

        pygame.display.flip()

        await asyncio.sleep(0)

    pygame.quit()
    sys.exit()


asyncio.run(main())