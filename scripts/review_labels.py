"""Review editor. KIẾN THỨC BỔ SUNG."""
import argparse
import copy
import json
import tkinter as tk
from tkinter import messagebox
from pathlib import Path
from PIL import Image, ImageTk
from auto_label import CLASSES, write_result
from traffic_classes import DISPLAY


def area(box):
    x1, y1, x2, y2 = box
    return max(0, x2-x1) * max(0, y2-y1)


def smallest_hit(boxes, x, y):
    hits = [i for i, b in enumerate(boxes) if b['xyxy'][0] <= x <= b['xyxy'][2] and b['xyxy'][1] <= y <= b['xyxy'][3]]
    return min(hits, key=lambda i: area(boxes[i]['xyxy'])) if hits else None


def duplicate_suggestions(boxes, iou_threshold=0.7, containment_threshold=0.9):
    """Class-aware greedy NMS candidates plus intersection/min(area) candidates."""
    order = sorted(range(len(boxes)), key=lambda i: boxes[i].get('confidence') or 0, reverse=True)
    suppressed = set()
    proposals = []
    for position, i in enumerate(order):
        for j in order[position+1:]:
            if boxes[i]['class_id'] != boxes[j]['class_id']:
                continue
            a, b = boxes[i]['xyxy'], boxes[j]['xyxy']
            intersection = area([max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])])
            union = area(a)+area(b)-intersection
            iou = intersection/union if union else 0
            containment = intersection/min(area(a), area(b)) if min(area(a), area(b)) else 0
            nms = i not in suppressed and iou >= iou_threshold
            if nms:
                suppressed.add(j)
            if nms or containment >= containment_threshold:
                proposals.append((i, j, iou, containment, nms))
    return proposals


class Reviewer:
    def __init__(self, root, paths):
        self.root, self.paths = root, paths
        self.index = 0
        self.selected = None
        self.drag = None
        self.history = []
        self.mode = tk.StringVar(value='select')
        self.class_id = tk.IntVar(value=0)
        self.status = tk.StringVar()
        self.stats = tk.StringVar()
        self.states = {p: json.loads(p.read_text(encoding='utf-8')) for p in paths}
        body = tk.Frame(root)
        body.pack()
        self.canvas = tk.Canvas(body, width=1000, height=650, background='#222222')
        self.canvas.pack(side='left')
        self.listbox = tk.Listbox(body, width=38, exportselection=False)
        self.listbox.pack(side='left', fill='y')
        self.listbox.bind('<<ListboxSelect>>', self.from_list)
        controls = tk.Frame(root)
        controls.pack()
        for value in ('select', 'add', 'replace'):
            tk.Radiobutton(controls, text=value, variable=self.mode, value=value, command=self.cancel).pack(side='left')
        for cid, name in enumerate(CLASSES):
            tk.Radiobutton(controls, text=DISPLAY[cid], variable=self.class_id, value=cid, command=self.change_class).pack(side='left')
        buttons = tk.Frame(root)
        buttons.pack()
        for label, command in [('Delete', self.delete), ('Save Ctrl+S', self.save), ('Previous ←', lambda: self.navigate(-1)), ('Next →', lambda: self.navigate(1)), ('Undo Ctrl+Z', self.undo), ('Suggest duplicates', self.suggest)]:
            tk.Button(buttons, text=label, command=command).pack(side='left')
        tk.Label(root, textvariable=self.stats).pack()
        tk.Label(root, textvariable=self.status, wraplength=1250).pack()
        self.canvas.bind('<ButtonPress-1>', self.press)
        self.canvas.bind('<B1-Motion>', self.motion)
        self.canvas.bind('<ButtonRelease-1>', self.release)
        for key, callback in [('<Tab>', self.cycle), ('<Delete>', self.delete), ('<Control-s>', self.save), ('<Control-z>', self.undo), ('<Escape>', self.cancel), ('<Right>', lambda: self.navigate(1)), ('<Left>', lambda: self.navigate(-1))]:
            root.bind(key, lambda event, action=callback: (action(), 'break')[1])
        for cid in range(len(CLASSES)):
            root.bind(str(cid+1), lambda event, value=cid: self.class_id.set(value))
        tk.Button(buttons, text='Confirm background', command=self.confirm_background).pack(side='left')
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.load()

    def confirm_background(self):
        if self.result['boxes']:
            messagebox.showwarning('Background', 'Remove boxes manually before confirming background.')
            return
        if messagebox.askyesno('Background', 'Confirm this is an empty background image?'):
            self.remember()
            self.result['background_confirmed'] = True
            self.save()

    def dirty(self):
        return self.result != self.saved

    def remember(self):
        self.history.append(copy.deepcopy(self.result))

    def load(self):
        self.result = copy.deepcopy(self.states[self.paths[self.index]])
        self.saved = copy.deepcopy(self.result)
        self.history = []
        self.selected = self.drag = None
        with Image.open(self.result['image']) as source:
            image = source.convert('RGB')
        image.thumbnail((1000, 650))
        self.width, self.height = image.size
        self.photo = ImageTk.PhotoImage(image)
        self.status.set(f'{self.index+1}/{len(self.paths)} {self.paths[self.index].name} | {self.result.get("reasons", [])} | Inspect entire image')
        self.redraw()

    def redraw(self):
        self.canvas.delete('all')
        self.canvas.create_image(0, 0, anchor='nw', image=self.photo)
        self.listbox.delete(0, 'end')
        for i, box in enumerate(self.result['boxes']):
            coords = box['xyxy']
            pixels = [coords[0]*self.width, coords[1]*self.height, coords[2]*self.width, coords[3]*self.height]
            confidence = box.get('confidence')
            score = f'{confidence:.3f}' if confidence is not None else 'manual'
            label = f'{i+1}: {CLASSES[box["class_id"]]} {score}'
            color = 'yellow' if i == self.selected else 'red'
            self.canvas.create_rectangle(*pixels, outline=color, width=2)
            self.canvas.create_text(pixels[0], pixels[1], anchor='nw', text=label, fill=color)
            self.listbox.insert('end', label)
            if i == self.selected:
                self.listbox.selection_set(i)
                x1, y1, x2, y2 = pixels
                for x, y in [(x1,y1),((x1+x2)/2,y1),(x2,y1),(x1,(y1+y2)/2),(x2,(y1+y2)/2),(x1,y2),((x1+x2)/2,y2),(x2,y2)]:
                    self.canvas.create_rectangle(x-4,y-4,x+4,y+4, fill='yellow')
        reviewed = sum(bool(r.get('reviewed')) for r in self.states.values())
        warned = sum(bool(r.get('reasons')) for r in self.states.values())
        self.stats.set(f'Reviewed {reviewed} | Unreviewed {len(self.paths)-reviewed} | Warnings {warned} | Unsaved {self.dirty()}')

    def point(self, event):
        return [max(0,min(1,event.x/self.width)), max(0,min(1,event.y/self.height))]

    def press(self, event):
        point = self.point(event)
        self.drag = None
        if self.mode.get() in ('add', 'replace'):
            if self.mode.get() == 'add' or self.selected is not None:
                self.drag = dict(start=point, kind=self.mode.get(), preview=None)
            return
        # Handles of the explicitly selected box take priority near its border.
        if self.selected is not None:
            box = self.result['boxes'][self.selected]['xyxy']
            x, y = point
            horizontal = 'l' if abs(x-box[0])*self.width <= 7 else ('r' if abs(x-box[2])*self.width <= 7 else '')
            vertical = 't' if abs(y-box[1])*self.height <= 7 else ('b' if abs(y-box[3])*self.height <= 7 else '')
            if (horizontal or vertical) and box[0]-7/self.width <= x <= box[2]+7/self.width and box[1]-7/self.height <= y <= box[3]+7/self.height:
                self.drag = dict(start=point, kind=horizontal+vertical, original=box[:], preview=None)
                return
        self.selected = smallest_hit(self.result['boxes'], *point)
        if self.selected is not None:
            self.class_id.set(self.result['boxes'][self.selected]['class_id'])
            self.drag = dict(start=point, kind='move', original=self.result['boxes'][self.selected]['xyxy'][:], preview=None)
        self.redraw()

    def motion(self, event):
        if self.drag is None:
            return
        x, y = self.point(event)
        sx, sy = self.drag['start']
        kind = self.drag['kind']
        if kind in ('add', 'replace'):
            coords = [sx, sy, x, y]
        else:
            coords = self.drag['original'][:]
            if kind == 'move':
                dx = max(-coords[0], min(1-coords[2], x-sx))
                dy = max(-coords[1], min(1-coords[3], y-sy))
                coords = [coords[0]+dx, coords[1]+dy, coords[2]+dx, coords[3]+dy]
            else:
                if 'l' in kind: coords[0] = x
                if 'r' in kind: coords[2] = x
                if 't' in kind: coords[1] = y
                if 'b' in kind: coords[3] = y
        coords = [min(coords[0],coords[2]), min(coords[1],coords[3]), max(coords[0],coords[2]), max(coords[1],coords[3])]
        self.drag['preview'] = coords
        self.canvas.delete('preview')
        self.canvas.create_rectangle(coords[0]*self.width,coords[1]*self.height,coords[2]*self.width,coords[3]*self.height, outline='#00ff00', dash=(6,4), width=2, tags='preview')

    def release(self, event):
        if self.drag is None:
            return
        self.motion(event)
        coords = self.drag['preview']
        kind = self.drag['kind']
        if coords and (coords[2]-coords[0])*self.width >= 3 and (coords[3]-coords[1])*self.height >= 3:
            changed = kind == 'add' or coords != self.result['boxes'][self.selected]['xyxy']
            if changed:
                self.remember()
                if kind == 'add':
                    self.result['boxes'].append(dict(class_id=self.class_id.get(), xyxy=coords, confidence=None))
                    self.selected = len(self.result['boxes'])-1
                else:
                    self.result['boxes'][self.selected]['xyxy'] = coords
                    self.result['boxes'][self.selected]['confidence'] = None
        self.cancel()

    def cancel(self):
        self.drag = None
        self.redraw()

    def from_list(self, event):
        selection = self.listbox.curselection()
        if selection:
            self.selected = selection[0]
            self.class_id.set(self.result['boxes'][self.selected]['class_id'])
            self.cancel()

    def cycle(self):
        if self.result['boxes']:
            self.selected = 0 if self.selected is None else (self.selected+1)%len(self.result['boxes'])
            self.class_id.set(self.result['boxes'][self.selected]['class_id'])
            self.cancel()

    def change_class(self):
        if self.mode.get() != 'add' and self.selected is not None and self.result['boxes'][self.selected]['class_id'] != self.class_id.get():
            self.remember()
            self.result['boxes'][self.selected]['class_id'] = self.class_id.get()
            self.result['boxes'][self.selected]['confidence'] = None
            self.redraw()

    def delete(self):
        if self.selected is not None:
            self.remember()
            self.result['boxes'].pop(self.selected)
            self.selected = None
            self.cancel()

    def undo(self):
        self.drag = None
        if self.history:
            self.result = self.history.pop()
            self.selected = None
        self.redraw()

    def save(self):
        if self.drag is not None:
            self.status.set('Finish or cancel the drag before saving.')
            return False
        path = self.paths[self.index]
        if json.loads(path.read_text(encoding='utf-8')) != self.states[path]:
            messagebox.showerror('Changed on disk', 'Reload the reviewer before saving external changes.')
            return False
        if self.saved.get('reviewed') and self.dirty() and not messagebox.askyesno('Reviewed label', 'Overwrite this previously reviewed label with your edits?'):
            return False
        try:
            self.result['reviewed'] = True
            write_result(path, self.result)
        except OSError as exc:
            messagebox.showerror('Save failed', str(exc))
            return False
        self.states[path] = copy.deepcopy(self.result)
        self.saved = copy.deepcopy(self.result)
        self.redraw()
        return True

    def may_leave(self):
        if self.drag is not None:
            self.cancel()
        if not self.dirty():
            return True
        answer = messagebox.askyesnocancel('Unsaved edits', 'Save edits before leaving this image?')
        return self.save() if answer else answer is False

    def navigate(self, delta):
        target = max(0,min(len(self.paths)-1,self.index+delta))
        if target != self.index and self.may_leave():
            self.index = target
            self.load()

    def close(self):
        if self.may_leave():
            self.root.destroy()

    def suggest(self):
        proposals = duplicate_suggestions(self.result['boxes'])
        lines = [f'{i+1} / {j+1}: IoU={iou:.2f}, containment={containment:.2f}, NMS={nms}' for i,j,iou,containment,nms in proposals]
        messagebox.showinfo('Duplicate candidates — inspect manually', '\n'.join(lines) if lines else 'No candidates. No boxes changed.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--annotations', type=Path, default=Path('datasets/traffic_signs/annotations'))
    args = parser.parse_args()
    paths = list(args.annotations.rglob('*.json'))
    paths.sort(key=lambda p: (json.loads(p.read_text(encoding='utf-8')).get('reviewed', False), not bool(json.loads(p.read_text(encoding='utf-8')).get('reasons')), str(p)))
    if not paths:
        raise SystemExit('No annotations found.')
    root = tk.Tk()
    root.title('Traffic sign label review')
    Reviewer(root, paths)
    root.mainloop()


if __name__ == '__main__':
    main()
