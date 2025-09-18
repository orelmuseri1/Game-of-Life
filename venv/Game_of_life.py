import pygame
import sys

pygame.init()

# ---------- Screen & Layout ----------
info = pygame.display.Info()
screen_width = int(info.current_w / 2)
screen_height = int(info.current_h / 2)

SQUARE_SIZE = 10
TOP_BAR_H = 80  # height of the top UI bar

# Snap screen size to SQUARE_SIZE grid (for clean board)
snap_w = screen_width - screen_width % SQUARE_SIZE
snap_h = screen_height - screen_height % SQUARE_SIZE

WIN_W = snap_w
WIN_H = snap_h + TOP_BAR_H
SCREEN = pygame.display.set_mode((WIN_W, WIN_H))
pygame.display.set_caption("Game of Life")

# Board rect is everything below the top bar
BOARD_RECT = pygame.Rect(0, TOP_BAR_H, WIN_W, WIN_H - TOP_BAR_H)

# ---------- Colors ----------
BG = (22, 22, 26)
PANEL = (36, 36, 44)
CELL_ON = (20, 20, 20)        # alive
CELL_OFF = (235, 235, 240)    # dead
GRID_LINE = (180, 180, 190)   # grid line color (subtle)
BTN = (0, 120, 215)
BTN_HOVER = (0, 95, 175)
BTN_TEXT = (255, 255, 255)
TEXT_MUTED = (180, 180, 190)

# ---------- Button ----------
button_width, button_height = 180, 30
button_x = (WIN_W - button_width) // 2
button_y = (TOP_BAR_H - button_height) // 2 + 20
button_rect = pygame.Rect(button_x, button_y, button_width, button_height)

font = pygame.font.SysFont(None, 28)
title_font = pygame.font.SysFont(None, 60, bold=False)

# ---------- Board State ----------
cols = BOARD_RECT.width // SQUARE_SIZE
rows = BOARD_RECT.height // SQUARE_SIZE
alive = set()  # set of (col, row)

to_alive = set()  # cells that should become alive now
to_dead  = set()
gun_button_width, gun_button_height = 180, 30
gun_button_x = button_rect.right + 20  # place it to the right of Setup button
gun_button_y = button_rect.y
gun_button_rect = pygame.Rect(gun_button_x, gun_button_y, gun_button_width, gun_button_height)

def add_gosper_glider_gun(x, y):
    gun_pattern = [
        (0, 4), (0, 5), (1, 4), (1, 5),

        (10, 4), (10, 5), (10, 6),
        (11, 3), (11, 7),
        (12, 2), (12, 8),
        (13, 2), (13, 8),
        (14, 5),
        (15, 3), (15, 7),
        (16, 4), (16, 5), (16, 6),
        (17, 5),

        (20, 2), (20, 3), (20, 4),
        (21, 2), (21, 3), (21, 4),
        (22, 1), (22, 5),
        (24, 0), (24, 1), (24, 5), (24, 6),

        (34, 2), (34, 3),
        (35, 2), (35, 3)
    ]
    for dx, dy in gun_pattern:
        set_cell(x + dx, y + dy,True)

def my_rule1(c, r, is_alive, ncount):
    # Example: any cell on the left edge always alive
    if is_alive:
        if ncount <2:
            return "dead"
        elif ncount == 2 or ncount == 3:
            return "alive"
        elif ncount >3:
            return "dead"
    else:
        if ncount == 3:
            return "alive"
    return None

def check_board_with_rules(rules):
    to_alive.clear()
    to_dead.clear()
    for r in range(rows):
        for c in range(cols):
            is_alive = (c, r) in alive

            # Count neighbors
            ncount = sum(
                (nc, nr) in alive
                for nc in (c - 1, c, c + 1)
                for nr in (r - 1, r, r + 1)
                if not (nc == c and nr == r) and 0 <= nc < cols and 0 <= nr < rows
            )

            # Apply rules
            action = None
            for rule in rules:
                result = rule(c, r, is_alive, ncount)
                if result is not None:
                    action = result
                    break  # stop at first rule that applies

            # Default if no rules matched (classic Conway’s rules)
            if action is None:
                if is_alive and (ncount < 2 or ncount > 3):
                    action = "dead"
                elif not is_alive and ncount == 3:
                    action = "alive"

            # Add to diffs
            if action == "alive" and not is_alive:
                to_alive.add((c, r))
            elif action == "dead" and is_alive:
                to_dead.add((c, r))

def apply_cell_diffs(born_set, die_set):
    dirty_rects = []
    for (c, r) in born_set:
        set_cell(c, r, True)
        draw_cell(c, r)
        dirty_rects.append(cell_rect(c, r))
    for (c, r) in die_set:
        set_cell(c, r, False)
        draw_cell(c, r)
        dirty_rects.append(cell_rect(c, r))
    if dirty_rects:
        pygame.display.update(dirty_rects)  # update only changed areas

def draw_top_bar(setup_faze: bool):
    """Draw the top panel with title and button."""
    pygame.draw.rect(SCREEN, PANEL, pygame.Rect(0, 0, WIN_W, TOP_BAR_H))

    hovered = gun_button_rect.collidepoint(pygame.mouse.get_pos())
    pygame.draw.rect(
        SCREEN, BTN_HOVER if hovered else BTN, gun_button_rect, border_radius=10
    )
    txt = font.render("Add Glider Gun", True, BTN_TEXT)
    txt_rect = txt.get_rect(center=gun_button_rect.center)
    SCREEN.blit(txt, txt_rect)

    # Title (centered, above the button)
    title_surf = title_font.render("Game of Life", True, TEXT_MUTED)
    title_rect = title_surf.get_rect(
        center=(WIN_W // 2, button_rect.top - title_surf.get_height() // 2)
    )
    SCREEN.blit(title_surf, title_rect)

    # Button (center)
    mouse_pos = pygame.mouse.get_pos()
    hovered = button_rect.collidepoint(mouse_pos)
    pygame.draw.rect(SCREEN, BTN_HOVER if hovered else BTN, button_rect, border_radius=10)

    label = "Setup Complete" if setup_faze else "Back to Setup"
    txt = font.render(label, True, BTN_TEXT)
    txt_rect = txt.get_rect(center=button_rect.center)
    SCREEN.blit(txt, txt_rect)

def draw_grid():
    # thin grid lines (optional, comment out if you don’t want them)
    for c in range(cols + 1):
        x = BOARD_RECT.x + c * SQUARE_SIZE
        pygame.draw.line(SCREEN, GRID_LINE, (x, BOARD_RECT.y), (x, BOARD_RECT.bottom), 1)
    for r in range(rows + 1):
        y = BOARD_RECT.y + r * SQUARE_SIZE
        pygame.draw.line(SCREEN, GRID_LINE, (BOARD_RECT.x, y), (BOARD_RECT.right, y), 1)

def cell_rect(col, row):
    x = BOARD_RECT.x + col * SQUARE_SIZE
    y = BOARD_RECT.y + row * SQUARE_SIZE
    return pygame.Rect(x, y, SQUARE_SIZE, SQUARE_SIZE)

def draw_cell(col, row):
    color = CELL_ON if (col, row) in alive else CELL_OFF
    pygame.draw.rect(SCREEN, color, cell_rect(col, row))

def draw_board():
    """Draw the whole board from state and overlay grid lines (optional)."""
    # board background
    pygame.draw.rect(SCREEN, BG, BOARD_RECT)

    # cells from state
    for r in range(rows):
        for c in range(cols):
            draw_cell(c, r)
    draw_grid()

def set_cell(col, row, alive_flag: bool):
    if 0 <= col < cols and 0 <= row < rows:
        if alive_flag:
            alive.add((col, row))
        else:
            alive.discard((col, row))

def main():
    clock = pygame.time.Clock()
    running = True
    setup_faze = True  # True = edit cells, False = (later) run sim, etc.

    while running:
        # --- Handle input events ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if button_rect.collidepoint(event.pos):
                    setup_faze = not setup_faze  # toggle mode
                    print(f"Mode -> {'SETUP' if setup_faze else 'RUN'}")
                elif gun_button_rect.collidepoint(event.pos):
                    print("Adding Gosper Glider Gun!")
                    # Example: place it at cell (5,5)
                    add_gosper_glider_gun(5, 5)
                elif BOARD_RECT.collidepoint(event.pos) and setup_faze:
                    mx, my = event.pos
                    col = (mx - BOARD_RECT.x) // SQUARE_SIZE
                    row = (my - BOARD_RECT.y) // SQUARE_SIZE

                    if event.button == 1:
                        set_cell(col, row, True)
                    elif event.button == 3:
                        set_cell(col, row, False)

            elif event.type == pygame.MOUSEMOTION and setup_faze:
                if BOARD_RECT.collidepoint(event.pos):
                    mx, my = event.pos
                    col = (mx - BOARD_RECT.x) // SQUARE_SIZE
                    row = (my - BOARD_RECT.y) // SQUARE_SIZE
                    buttons = pygame.mouse.get_pressed(num_buttons=3)
                    if buttons[0]:
                        set_cell(col, row, True)
                    elif buttons[2]:
                        set_cell(col, row, False)




        STEP_MS = 100  # one step every 0.1 sec
        last_step = 0
        now = pygame.time.get_ticks()
        if not setup_faze and now - last_step >= STEP_MS:
            check_board_with_rules([my_rule1])  # apply your rules
            if to_alive or to_dead:
                apply_cell_diffs(to_alive, to_dead)
                to_alive.clear()
                to_dead.clear()
            last_step = now

        # --- Draw frame ---
        if setup_faze:
            SCREEN.fill(BG)
            draw_top_bar(setup_faze)
            draw_board()
            pygame.display.flip()
        else:
            # In RUN mode you don’t need full redraw each frame,
            # but you can keep it simple if you like
            SCREEN.fill(BG)
            draw_top_bar(setup_faze)
            draw_board()
            pygame.display.flip()

        clock.tick(60)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
