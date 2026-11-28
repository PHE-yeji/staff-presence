from PIL import Image, ImageDraw


def canvas(size=(1000, 650), background="white"):
    return Image.new("RGB", size, background)


def ruled(count=5, *, spacing=18, notes=False, grid=False, box=(70, 200, 930), size=(1000, 650)):
    image = canvas(size)
    draw = ImageDraw.Draw(image)
    left, top, right = box
    for n in range(count):
        draw.line((left, top+n*spacing, right, top+n*spacing), fill="black", width=2)
    if grid:
        for x in [left, (left+right)//2, right]:
            draw.line((x, top, x, top+(count-1)*spacing), fill="black", width=2)
    if notes:
        for n, x in enumerate(range(left+80, right-30, 100)):
            y = top + (1+n % 6)*spacing/2
            draw.ellipse((x-10, y-6, x+10, y+6), fill="black")
            draw.line((x+9,y,x+9,y-45), fill="black", width=2)
    return image

