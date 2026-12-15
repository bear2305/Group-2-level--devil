# Group-2-level--devil
computer graphics assignments

Level Devil
Troll Platformer





# How the camera works, in simple English

## The big idea

Your level is a huge picture, much bigger than the screen. The camera is like a **small frame you slide over that picture**. Whatever is inside the frame is what the player sees.

The game never moves the camera in a physical sense. It just remembers **where the frame is**, and draws everything shifted by that amount.

## Step 1: Two kinds of positions

- **World position** is where something really is in the level. A block at column 10 is always at x = 480 (10 × 48). This never changes.
- **Screen position** is where it appears on your monitor.

To get from one to the other, you subtract the camera's position:

```
screen position = world position - camera position
```

If the camera moves 100 pixels right, everything is drawn 100 pixels to the left. That is why it looks like the camera is moving.

## Step 2: Follow the player

Every frame, the camera needs to know where to look. The simplest way is to put the player in the center of the screen. That works, but it feels stiff, so the code adds three improvements.

## Step 3: Dead-zone

Imagine an invisible box around the center of the screen. While the player moves **inside the box**, the camera stays still. Only when the player pushes against the **edge of the box** does the camera start moving.

Without this, the screen would shake every time you take a tiny step or a small jump.

## Step 4: Smoothing

The camera does not jump straight to where it wants to be. Each frame it moves only a small part of the way, about 12% of the remaining distance:

```
camera = camera + (target - camera) * 0.12
```

When the target is far away, the camera moves fast. As it gets closer, it slows down. The result is a soft, gliding feeling. Once it is almost there (less than 0.35 pixels away), it just snaps into place so it doesn't creep forever.

## Step 5: Clamping

The camera should never show empty space outside the level. So the code limits where the camera can be: not further left than the left wall, not further right than the right wall, and the same for up and down. If the level is smaller than the screen, the camera just centers it.

## Step 6: Zoom

Zoom changes **how much of the world fits in the frame**:

- Zoom in → the frame is smaller, so you see less, bigger.
- Zoom out → the frame is bigger, so you see more, smaller.

The game draws the frame's contents onto a temporary picture, then stretches or shrinks that picture to fill the screen.

## Step 7: Only draw what you can see

A level can have thousands of tiles, and drawing all of them every frame is wasteful. So the code works out which tile columns and rows are inside the camera frame and only loops over those. This is called **culling**.

Anything that still hangs slightly over the edge gets cut off automatically by the surface it is drawn on. This is called **clipping**.

## Step 8: Parallax

Background layers (clouds, hills) move **slower than the camera**. Clouds move at 8% of the speed, far hills at 20%, near hills at 40%, and the real tiles at 100%. Things that move slower look farther away, which gives the scene depth.

## Step 9: Two players

In two-player mode, each player gets their **own camera** and their **own rectangle on the screen**. They work exactly the same way, just independently. The minimap is a third view that shows the whole level at a tiny scale.

## The whole thing in one sentence

Each frame: **find where the camera wants to be → move toward it smoothly → keep it inside the level → draw everything shifted by the camera position, but only what is visible.**
