import pygame
pygame.init()
width,height = 800,600
screen = pygame.display.set_mode((width,height))
pygame.display.set_caption("level devil")
clock = pygame.time.Clock()


#statics setup 
player = pygame.Rect(373,275,50,50)  # .Rect(x, y, width, height)
player_speed = 10



running = True

#In loop
while running:
      for event in pygame.event.get():
          if event.type == pygame.QUIT:
             running = False


#keyboard logic event section
      keys = pygame.key.get_pressed()
      if keys[pygame.K_RIGHT] and player.right <= width :
          player.x += player_speed
          
      elif keys[pygame.K_LEFT] and player.left >= 0 :
          player.x -= player_speed

      elif keys[pygame.K_UP] and player.top >= 0 :
          player.y -= player_speed

      elif keys[pygame.K_DOWN] and player.bottom <= height :
          player.y += player_speed
      else:
          pass
      
      screen.fill((255,255,255))#choose white temporal backgroud for refreshing the screen in the while loop
      pygame.draw.rect(screen,(0,200,150),player)  # .draw.rect(surface,color,Rect,width=0) -> Rect 
      pygame.display.flip()

     #clock speed
      clock.tick(60) 

pygame.quit()

