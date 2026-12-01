
import pygame

pygame.init()

# Create game window
screen = pygame.display.set_mode((800, 600))
pygame.display.set_caption("My First Sprite Animation")

clock = pygame.time.Clock()

# Load animation frames
run_frames = [pygame.image.load("sprites/blue-run/tile2.png").convert_alpha(),
    pygame.image.load("sprites/blue-run/tile3.png").convert_alpha(),
    pygame.image.load("sprites/blue-run/tile4.png").convert_alpha(),
    pygame.image.load("sprites/blue-run/tile5.png").convert_alpha(),
    pygame.image.load("sprites/blue-run/tile6.png").convert_alpha(),
    pygame.image.load("sprites/blue-run/tile7.png").convert_alpha()
]


# Character position
x = 100
y = 350

# Animation variables
frame_index = 0
animation_speed = 0.15

running = True

while running:

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Update animation
    frame_index += animation_speed

    if frame_index >= len(run_frames):
        frame_index = 0

    # Select current frame
    current_image = run_frames[int(frame_index)]

    # Draw everything
    screen.fill((40, 40, 50))

    screen.blit(current_image, (x, y))

    pygame.display.flip()

    clock.tick(60)

pygame.quit()

