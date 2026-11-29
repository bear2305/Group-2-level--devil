import pygame
pygame.init()
width,height = 800,600
screen = pygame.display.set_mode((width,height))
pygame.display.set_caption("level devil")


#statics setup 
player = pygame.Rect(373,275,50,50)
player_speed = 5



running = True

#In loop
while running:
      for event in pygame.event.get():
          if event.type == pygame.QUIT:
             running = False


      keys = pygame.key.get_pressed()
      if keys[pygame.K_LEFT]:
          player.x -= player_speed
      elif keys[pygame.K_RIGHT]:
          player.x += player_speed
      elif keys[pygame.K_UP]:
          player.y += player_speed
      elif keys[pygame.K_DOWN]:
          player.y -= player_speed
      else:
          pass

      pygame.draw.rect(screen,(0,200,150),player)
      pygame.display.flip()



pygame.quit()

