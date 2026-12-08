"""Mouse review of proposals. KIẾN THỨC BỔ SUNG."""
import argparse
import json
import tkinter as tk
from pathlib import Path
from PIL import Image, ImageTk
from auto_label import CLASSES, write_result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--annotations', type=Path, default=Path('datasets/sorting_objects/annotations'))
    args = parser.parse_args()
    paths = list(args.annotations.rglob('*.json'))
    paths.sort(key=lambda p: (json.loads(p.read_text(encoding='utf-8'))['reviewed'], not bool(json.loads(p.read_text(encoding='utf-8'))['reasons']), str(p)))
    if not paths:
        raise SystemExit('No annotations. Run auto_label.py first.')
    root = tk.Tk()
    root.title('Robot label review')
    index = 0
    selected = None
    start = None
    result = {}
    photo = None
    width = height = 1
    mode = tk.StringVar(value='select')
    class_id = tk.IntVar(value=0)
    status = tk.StringVar()
    canvas = tk.Canvas(root, width=1000, height=650)
    canvas.pack()

    def redraw():
        canvas.delete('all')
        canvas.create_image(0, 0, anchor='nw', image=photo)
        for i, box in enumerate(result['boxes']):
            x1, y1, x2, y2 = box['xyxy']
            color = 'yellow' if i == selected else 'red'
            canvas.create_rectangle(x1*width, y1*height, x2*width, y2*height, outline=color, width=2)
            canvas.create_text(x1*width, y1*height, anchor='nw', text=CLASSES[box['class_id']], fill=color)

    def load():
        nonlocal result, photo, width, height, selected
        result = json.loads(paths[index].read_text(encoding='utf-8'))
        with Image.open(result['image']) as source:
            image = source.convert('RGB')
        image.thumbnail((1000, 650))
        width, height = image.size
        photo = ImageTk.PhotoImage(image)
        selected = None
        status.set(f'{index+1}/{len(paths)} | reviewed={result["reviewed"]} | {result["reasons"]} | Inspect ENTIRE image for missed objects')
        redraw()

    def press(event):
        nonlocal start, selected
        start = (max(0, min(1, event.x/width)), max(0, min(1, event.y/height)))
        if mode.get() == 'select':
            selected = None
            for i in reversed(range(len(result['boxes']))):
                x1, y1, x2, y2 = result['boxes'][i]['xyxy']
                if x1 <= start[0] <= x2 and y1 <= start[1] <= y2:
                    selected = i
                    class_id.set(result['boxes'][i]['class_id'])
                    break
            redraw()

    def release(event):
        if start is None or mode.get() == 'select':
            return
        end = (max(0, min(1, event.x/width)), max(0, min(1, event.y/height)))
        coordinates = [min(start[0], end[0]), min(start[1], end[1]), max(start[0], end[0]), max(start[1], end[1])]
        if (coordinates[2]-coordinates[0])*width < 3 or (coordinates[3]-coordinates[1])*height < 3:
            return
        box = dict(class_id=class_id.get(), xyxy=coordinates, confidence=None)
        if mode.get() == 'replace' and selected is not None:
            result['boxes'][selected] = box
        elif mode.get() == 'add':
            result['boxes'].append(box)
        redraw()

    def change_class():
        if selected is not None:
            result['boxes'][selected]['class_id'] = class_id.get()
            redraw()

    def delete():
        nonlocal selected
        if selected is not None:
            result['boxes'].pop(selected)
            selected = None
            redraw()

    def save():
        result['reviewed'] = True
        write_result(paths[index], result)
        status.set('Saved reviewed labels. Next to continue.')

    def navigate(delta):
        nonlocal index
        index = max(0, min(len(paths)-1, index+delta))
        load()

    canvas.bind('<ButtonPress-1>', press)
    canvas.bind('<ButtonRelease-1>', release)
    controls = tk.Frame(root)
    controls.pack()
    for value in ('select', 'add', 'replace'):
        tk.Radiobutton(controls, text=value, variable=mode, value=value).pack(side='left')
    for cid, name in enumerate(CLASSES):
        tk.Radiobutton(controls, text=name, variable=class_id, value=cid, command=change_class).pack(side='left')
    for text, command in [('Delete', delete), ('Save reviewed', save), ('Previous', lambda: navigate(-1)), ('Next (discard unsaved)', lambda: navigate(1))]:
        tk.Button(root, text=text, command=command).pack(side='left')
    tk.Label(root, textvariable=status, wraplength=950).pack()
    load()
    root.mainloop()


if __name__ == '__main__':
    main()
