"""Review editor. KIẾN THỨC BỔ SUNG."""
import argparse
import copy
import json
import tkinter as tk
from tkinter import messagebox, filedialog
from pathlib import Path
from PIL import Image, ImageTk
from auto_label import CLASSES
import os, tempfile

def write_result(path, result):
    """Flush each file then atomically replace; JSON remains authoritative."""
    rows=[]
    for box in result["boxes"]:
        x1,y1,x2,y2=box["xyxy"]
        rows.append(f"{box['class_id']} {(x1+x2)/2:.8f} {(y1+y2)/2:.8f} {x2-x1:.8f} {y2-y1:.8f}")
    for target,text in [(path.with_suffix(".txt"),"\n".join(rows)+("\n" if rows else "")),(path,json.dumps(result,ensure_ascii=False,indent=2))]:
        name=None
        try:
            with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=target.parent,delete=False,suffix=".tmp") as stream:
                name=stream.name;stream.write(text);stream.flush();os.fsync(stream.fileno())
            os.replace(name,target)
        finally:
            if name and os.path.exists(name):os.unlink(name)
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
    def __init__(self, root, paths, resume=None, on_position=None):
        self.root, self.paths = root, paths
        self.index = next((i for i,p in enumerate(paths) if str(p)==resume),0)
        self.on_position = on_position
        self.redo_history = []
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
        for cid, name in enumerate(CLASSES):
            tk.Radiobutton(controls, text=DISPLAY[cid], variable=self.class_id, value=cid, command=self.change_class).pack(side='left')
        buttons = tk.Frame(root)
        buttons.pack()
        for label, command in [('Xóa', self.delete), ('Lưu Ctrl+S', self.save), ('Trước ←', lambda: self.navigate(-1)), ('Tiếp →', lambda: self.navigate(1)), ('Hoàn tác Ctrl+Z', self.undo), ('Gợi ý trùng', self.suggest)]:
            tk.Button(buttons, text=label, command=command).pack(side='left')
        tk.Label(root, textvariable=self.stats).pack()
        tk.Label(root, textvariable=self.status, wraplength=1250).pack()
        self.canvas.bind('<ButtonPress-1>', self.press)
        self.canvas.bind('<ButtonPress-3>', self.right_select)
        self.canvas.bind('<Motion>', self.hover)
        self.canvas.bind('<B1-Motion>', self.motion)
        self.canvas.bind('<ButtonRelease-1>', self.release)
        for key, callback in [('<Tab>', self.cycle), ('<Delete>', self.delete), ('<Control-s>', self.save), ('<Control-z>', self.undo), ('<Control-y>', self.redo), ('<Escape>', self.cancel), ('<Right>', lambda: self.navigate(1)), ('<Left>', lambda: self.navigate(-1))]:
            root.bind(key, lambda event, action=callback: (action(), 'break')[1])
        for cid in range(len(CLASSES)):
            root.bind(str(cid+1), lambda event, value=cid: self.set_class(value))
        tk.Button(buttons, text='Xác nhận Background', command=self.confirm_background).pack(side='left')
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
        self.redo_history.clear()

    def load(self):
        self.result = copy.deepcopy(self.states[self.paths[self.index]])
        self.saved = copy.deepcopy(self.result)
        self.history = []
        self.redo_history = []
        if self.on_position:self.on_position(self.paths[self.index])
        self.selected = self.drag = None
        image_path=Path(self.result['image'])
        if not image_path.is_absolute():
            dataset=next(parent for parent in self.paths[self.index].parents if parent.name=='annotations').parent
            image_path=dataset/image_path
        with Image.open(image_path) as source:
            image = source.convert('RGB')
        image.thumbnail((1000, 650))
        self.width, self.height = image.size
        self.photo = ImageTk.PhotoImage(image)
        self.status.set(f'{self.index+1}/{len(self.paths)} {self.paths[self.index].name} | {self.result.get("reasons", [])} | Kiểm tra toàn bộ ảnh')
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
        self.stats.set(f'Đã kiểm tra {reviewed} | Chưa kiểm tra {len(self.paths)-reviewed} | Cảnh báo {warned} | Chưa lưu {self.dirty()}')

    def point(self, event):
        return [max(0,min(1,event.x/self.width)), max(0,min(1,event.y/self.height))]

    def set_class(self, value):
        self.class_id.set(value)
        self.change_class()

    def hit(self, point):
        # Selected box has priority at its handles; otherwise smallest hit wins.
        candidates=([self.selected] if self.selected is not None else [])+[i for i in sorted(range(len(self.result['boxes'])),key=lambda i:area(self.result['boxes'][i]['xyxy'])) if i!=self.selected]
        x,y=point
        for i in candidates:
            b=self.result['boxes'][i]['xyxy']
            if b[0]-7/self.width<=x<=b[2]+7/self.width and b[1]-7/self.height<=y<=b[3]+7/self.height:
                h='l' if abs(x-b[0])*self.width<=7 else ('r' if abs(x-b[2])*self.width<=7 else '')
                v='t' if abs(y-b[1])*self.height<=7 else ('b' if abs(y-b[3])*self.height<=7 else '')
                return i,h+v or 'move'
        return None,'add'

    def right_select(self,event):
        x,y=self.point(event)
        hits=[i for i,b in enumerate(self.result['boxes']) if b['xyxy'][0]<=x<=b['xyxy'][2] and b['xyxy'][1]<=y<=b['xyxy'][3]]
        hits.sort(key=lambda i:area(self.result['boxes'][i]['xyxy']))
        if hits:
            self.selected=hits[(hits.index(self.selected)+1)%len(hits)] if self.selected in hits else hits[0]
            self.class_id.set(self.result['boxes'][self.selected]['class_id'])
            self.cancel()
        return 'break'

    def hover(self,event):
        if self.drag:return
        _,kind=self.hit(self.point(event))
        cursor='crosshair' if kind=='add' else ('fleur' if kind=='move' else ('sb_h_double_arrow' if kind in ('l','r') else ('sb_v_double_arrow' if kind in ('t','b') else 'sizing')))
        self.canvas.configure(cursor=cursor)

    def press(self,event):
        point=self.point(event);index,kind=self.hit(point)
        self.selected=index
        if index is not None:self.class_id.set(self.result['boxes'][index]['class_id'])
        self.drag=dict(start=point,kind=kind,preview=None)
        if index is not None:self.drag['original']=self.result['boxes'][index]['xyxy'][:]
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
        if self.dirty():self.save()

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
        if self.selected is not None and self.result['boxes'][self.selected]['class_id'] != self.class_id.get():
            self.remember()
            self.result['boxes'][self.selected]['class_id'] = self.class_id.get()
            self.result['boxes'][self.selected]['confidence'] = None
            self.redraw()
            self.save()

    def delete(self):
        if self.selected is not None:
            self.remember()
            self.result['boxes'].pop(self.selected)
            self.selected = None
            self.cancel()
            self.save()

    def undo(self):
        self.drag = None
        if self.history:
            self.redo_history.append(copy.deepcopy(self.result))
            self.result = self.history.pop()
            self.selected = None
        self.redraw()
        if self.dirty():self.save()

    def redo(self):
        if self.redo_history:
            self.history.append(copy.deepcopy(self.result))
            self.result=self.redo_history.pop()
            self.selected=None
            self.redraw()
            self.save()

    def save(self):
        if self.drag is not None:
            self.status.set('Finish or cancel the drag before saving.')
            return False
        path = self.paths[self.index]
        if json.loads(path.read_text(encoding='utf-8')) != self.states[path]:
            messagebox.showerror('Changed on disk', 'Reload the reviewer before saving external changes.')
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
        self.status.set("Đã tự động lưu")
        return True

    def may_leave(self):
        if self.drag is not None:
            self.cancel()
        if not self.dirty():
            return True
        return self.save()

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


class GroupMenu:
    def __init__(self,root,dataset):
        self.root=root;self.dataset=dataset.resolve();self.selected='all'
        self.progress_file=self.dataset/'.review_progress.json'
        try:self.progress=json.loads(self.progress_file.read_text(encoding='utf-8'))
        except (OSError,ValueError):self.progress={}
        self.selected=self.progress.get('group','all')
        self.refresh()
    def refresh(self):
        from review_exchange import records
        for child in self.root.winfo_children():child.destroy()
        self.items=records(self.dataset)
        self.choice=tk.StringVar(value=self.selected)
        tk.Label(self.root,text='Chọn nhóm công việc review',font=('Arial',16)).pack(pady=12)
        groups=[('all','Tất cả ảnh')]+[(str(i),name) for i,name in enumerate(DISPLAY)]+[('multi','MULTI'),('background','Background')]
        for key,name in groups:
            count=sum(key=='all' or item['group']==key for item in self.items)
            tk.Radiobutton(self.root,text=f'{name}: {count} ảnh',variable=self.choice,value=key,indicatoron=False,width=35).pack(pady=2)
        for text,command in [('Bắt đầu review',self.start),('Xuất ZIP',self.export),('Nhập nhãn',self.import_labels)]:tk.Button(self.root,text=text,command=command,width=25).pack(pady=4)
    def chosen(self):
        self.selected=self.choice.get()
        return [i for i in self.items if self.selected=='all' or i['group']==self.selected]
    def start(self):
        items=self.chosen();paths=[i['annotation'] for i in items if i['annotation'].exists()]
        missing=len(items)-len(paths)
        if missing:messagebox.showwarning('Thiếu annotation',f'{missing} ảnh chưa có annotation; hãy tạo nhãn trước khi review/xuất.')
        if not paths:return
        paths.sort(key=lambda p:(json.loads(p.read_text(encoding='utf-8')).get('reviewed',False),str(p)))
        self.root.withdraw();window=tk.Toplevel(self.root);window.title('Kiểm tra nhãn biển báo')
        def position(path):
            self.progress={'group':self.selected,'image':str(path)}
            temporary=self.progress_file.with_suffix('.tmp')
            temporary.write_text(json.dumps(self.progress),encoding='utf-8');temporary.replace(self.progress_file)
        reviewer=Reviewer(window,paths,resume=self.progress.get('image'),on_position=position)
        def back():
            if reviewer.may_leave():window.destroy();self.root.deiconify();self.refresh()
        tk.Button(window,text='Quay lại chọn nhóm',command=back).pack(pady=5)
        window.protocol('WM_DELETE_WINDOW',back)
    def export(self):
        from review_exchange import export_group
        path=filedialog.asksaveasfilename(defaultextension='.zip',filetypes=[('ZIP','*.zip')])
        if not path:return
        try:export_group(self.dataset,self.chosen(),Path(path));messagebox.showinfo('Xuất ZIP','Đã xuất gói review. Hướng dẫn ở REVIEW_WINDOWS.txt.')
        except Exception as exc:messagebox.showerror('Không xuất được',str(exc))
    def import_labels(self):
        from review_exchange import import_package
        import zipfile,datetime
        path=filedialog.askopenfilename(filetypes=[('ZIP','*.zip')])
        if not path:return
        try:
            changes,conflicts=import_package(self.dataset,path)
            if conflicts:messagebox.showerror('Xung đột — chưa nhập','\n'.join(conflicts));return
            if not changes:messagebox.showinfo('Nhập nhãn','Không có thay đổi.');return
            if not messagebox.askyesno('Nhập nhãn',f'Nhập {len(changes)} nhãn đã thay đổi? Đã kiểm tra không có xung đột.'):return
            backup=self.dataset.parent.parent/'outputs'/'review_backups';backup.mkdir(parents=True,exist_ok=True)
            with zipfile.ZipFile(backup/('before_import_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.zip'),'x',zipfile.ZIP_DEFLATED) as z:
                for f in (self.dataset/'annotations').rglob('*'):
                    if f.is_file():z.write(f,f.relative_to(self.dataset))
            import_package(self.dataset,path,apply=True)
            messagebox.showinfo('Nhập nhãn',f'Đã nhập {len(changes)} nhãn.');self.refresh()
        except Exception as exc:messagebox.showerror('Không nhập được',str(exc))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--dataset',type=Path,default=Path(__file__).resolve().parents[1]/'datasets/traffic_signs')
    parser.add_argument('--annotations',type=Path,help='Tương thích đường dẫn annotations hiện có')
    args=parser.parse_args();dataset=args.annotations.parent if args.annotations else args.dataset
    root=tk.Tk();root.title('Phân công review dataset')
    GroupMenu(root,dataset);root.mainloop()

if __name__=='__main__':main()
