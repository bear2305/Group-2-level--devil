import pygame
pygame.init()
width,height = 1500,800 #old 800,600 currently 1500,800
screen = pygame.display.set_mode((width,height))
pygame.display.set_caption("level devil")
clock = pygame.time.Clock()


#statics setup 
player = pygame.Rect(373,275,50,50)  # .Rect(x, y, width, height)
player_speed = 6



#home page
h_bg = pygame.image.load("home_bg.jpeg").convert()
h_bg = pygame.transform.smoothscale(h_bg, (width,height))
home_btn_click = False
game_btn_click = False
game_mode = "none"



btn1_w = width/4 #200
btn1_h = height/6.67 #90
btn1_w_pos = (width/2)-(btn1_w/2)

btn4_w = width * 0.055
btn4_h = height * 0.063
btn4_w_pos = width - btn4_w

btn5_w = (width * 0.10)
btn5_h = height * 0.063
btn5_w_pos = width  - ( btn4_w * 0.02 )  - btn5_w - btn4_w 


btn1 = pygame.image.load("single_btn.jpg").convert()
btn1 = pygame.transform.smoothscale(btn1, (btn1_w,btn1_h))

btn2 = pygame.image.load("double_btn.jpg").convert()
btn2 = pygame.transform.smoothscale(btn2, (btn1_w,btn1_h))

btn3 = pygame.image.load("quit_btn.jpg").convert()
btn3 = pygame.transform.smoothscale(btn3, (btn1_w,btn1_h))

btn4 = pygame.image.load("close_btn.jpg").convert()
btn4 = pygame.transform.smoothscale(btn4, (btn4_w,btn4_h))

#GAME buttons
btn5 = pygame.image.load("home_btn.jpg").convert()
btn5 = pygame.transform.smoothscale(btn5, (btn5_w,btn5_h))



#get rect from image buttons
btn1_rect = btn1.get_rect(topleft=(btn1_w_pos,height*0.5))   #buttons position here updated with get rect
btn2_rect = btn2.get_rect(topleft=(btn1_w_pos,height*0.67))
btn3_rect = btn3.get_rect(topleft=(btn1_w_pos,height*0.84))

btn4_rect = btn4.get_rect(topleft=(btn4_w_pos,0))
btn5_rect = btn5.get_rect(topleft=(btn5_w_pos,0))



#i have sounds at same directory :
# "homepage_bg_music.wav"
# "jump.mp3"
# "explosion.wav"
# "entered_door.wav"
# "footstep.mp3

#and player 2 should have two split screen with two player running to the door and the thr small screen the map of the whole  area inbetwwen and at the bottom like what the assignmet says  




#GAME SPRITES
#tile1 in run is standing
blue_player_standing =  pygame.image.load("sprites/blue-run/tile1.png").convert_alpha() #blue player only for single player 
red_player_standing =  pygame.image.load("sprites/red-run/tile1.png").convert_alpha() #blue vs red on double player
game_door_image =  pygame.image.load("door.png").convert_alpha() 

blue_run_frames = [
    pygame.image.load("sprites/blue-run/tile2.png").convert_alpha(),
    pygame.image.load("sprites/blue-run/tile3.png").convert_alpha(),
    pygame.image.load("sprites/blue-run/tile4.png").convert_alpha(),
    pygame.image.load("sprites/blue-run/tile5.png").convert_alpha(),
    pygame.image.load("sprites/blue-run/tile6.png").convert_alpha(),
    pygame.image.load("sprites/blue-run/tile7.png").convert_alpha()
]

red_run_frames = [
    pygame.image.load("sprites/red-run/tile2.png").convert_alpha(),
    pygame.image.load("sprites/red-run/tile3.png").convert_alpha(),
    pygame.image.load("sprites/red-run/tile4.png").convert_alpha(),
    pygame.image.load("sprites/red-run/tile5.png").convert_alpha(),
    pygame.image.load("sprites/red-run/tile6.png").convert_alpha(),
    pygame.image.load("sprites/red-run/tile7.png").convert_alpha()
]

blue_jump_frames = [
    pygame.image.load("sprites/blue-jump/tile1.png").convert_alpha(),
    pygame.image.load("sprites/blue-jump/tile2.png").convert_alpha(),
    pygame.image.load("sprites/blue-jump/tile3.png").convert_alpha(),
    pygame.image.load("sprites/blue-jump/tile4.png").convert_alpha(),
    pygame.image.load("sprites/blue-jump/tile5.png").convert_alpha()
]

red_jump_frames = [
    pygame.image.load("sprites/red-jump/tile1.png").convert_alpha(),
    pygame.image.load("sprites/red-jump/tile2.png").convert_alpha(),
    pygame.image.load("sprites/red-jump/tile3.png").convert_alpha(),
    pygame.image.load("sprites/red-jump/tile4.png").convert_alpha(),
    pygame.image.load("sprites/red-jump/tile5.png").convert_alpha()
]

different_blocks = [
    pygame.image.load("sprites/blocks/tile1.png").convert_alpha(),
    pygame.image.load("sprites/blocks/tile2.png").convert_alpha(),
    pygame.image.load("sprites/blocks/tile3.png").convert_alpha(),
    pygame.image.load("sprites/blocks/tile4.png").convert_alpha(),
    pygame.image.load("sprites/blocks/tile5.png").convert_alpha()
]







'''
EXAMPLE

btn3_rect = btn3.get_rect(topleft=(350, 300))
# In your draw loop:
screen.blit(btn3, btn3_rect)
'''



running = True
game_state = "home_page"

#In loop
while running:
      for event in pygame.event.get():
          if event.type == pygame.QUIT:
             running = False
         #pygame.MOUSEBUTTONDOWN (click without release ) and event.button == 1 (left click) 
          elif event.type ==  pygame.MOUSEBUTTONDOWN and event.button == 1 :
             if game_state == "home_page":
                 if btn1_rect.collidepoint(event.pos) or btn2_rect.collidepoint(event.pos) or btn3_rect.collidepoint(event.pos) or btn4_rect.collidepoint(event.pos):
                      # running = False
                      home_btn_click = True
             elif game_state == "game_page":
                 if btn4_rect.collidepoint(event.pos) or btn5_rect.collidepoint(event.pos) :
                      # running = False
                      game_btn_click = True

          elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
             if home_btn_click and btn1_rect.collidepoint(event.pos):       #already activated on the homepage
                 game_state="game_page"
                 game_mode = "player1"                 
                 home_btn_click = False
             elif home_btn_click and btn2_rect.collidepoint(event.pos):
                 home_btn_click = False
                 game_state="game_page"
                 game_mode = "player2"
             elif home_btn_click and btn3_rect.collidepoint(event.pos):
                 home_btn_click = False
                 running = False

             elif home_btn_click and btn4_rect.collidepoint(event.pos):
                 home_btn_click = False
                 running = False
             elif game_btn_click and btn4_rect.collidepoint(event.pos):
                 game_btn_click = False
                 running = False
             elif game_btn_click and btn5_rect.collidepoint(event.pos):
                 game_btn_click = False
                 game_state = "home_page"
                 game_mode = "none"
                  
                           
 
        
             
          

      

      if game_state == "home_page" :
          screen.blit(h_bg, (0, 0))
          screen.blit(btn1,btn1_rect) #(350,300) compare to 800,600 of surface
          screen.blit(btn2,btn2_rect) #400_height
          screen.blit(btn3,btn3_rect) #505_height
          screen.blit(btn4,btn4_rect)

          pygame.display.flip()
          
             


      elif game_state == "game_page":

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
          screen.blit(btn4,btn4_rect)
          screen.blit(btn5,btn5_rect)
          pygame.draw.rect(screen,(0,200,150),player)  # .draw.rect(surface,color,Rect,width=0) -> Rect 
          pygame.display.flip()

      #clock speed
      clock.tick(60) 

pygame.quit()

