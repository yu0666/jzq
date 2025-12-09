import pickle
import os
import random
import numpy as np
from tqdm import tqdm
import tkinter as tk
from tkinter import messagebox, ttk
import threading

EMPTY = 0
BLACK = 1
WHITE = -1
drl = os.path.dirname(os.path.abspath(__file__))


class TicTacToeUI:
    def __init__(self, game_instance):
        self.game = game_instance
        self.root = tk.Tk()
        self.root.title("井字棋 AI")
        self.root.geometry("500x600")
        self.root.configure(bg='#2c3e50')

        # 设置主题
        self.setup_style()

        # 创建UI
        self.create_widgets()

        # 绑定事件
        self.bind_events()

        # 更新显示
        self.update_display()

    def setup_style(self):
        self.style = ttk.Style()
        self.style.theme_use('clam')

        # 配置颜色
        self.colors = {
            'bg': '#2c3e50',
            'fg': '#ecf0f1',
            'button_bg': '#34495e',
            'button_fg': '#ecf0f1',
            'board_bg': '#1a252f',
            'x_color': '#e74c3c',
            'o_color': '#3498db',
            'highlight': '#f1c40f'
        }

    def create_widgets(self):
        # 主框架
        main_frame = tk.Frame(self.root, bg=self.colors['bg'])
        main_frame.pack(expand=True, fill='both', padx=20, pady=20)

        # 标题
        title_label = tk.Label(
            main_frame,
            text="井字棋 AI",
            font=('Arial', 28, 'bold'),
            fg=self.colors['fg'],
            bg=self.colors['bg']
        )
        title_label.pack(pady=(0, 20))

        # 状态显示
        self.status_frame = tk.Frame(main_frame, bg=self.colors['bg'])
        self.status_frame.pack(pady=(0, 20))

        self.turn_label = tk.Label(
            self.status_frame,
            text="当前回合: ",
            font=('Arial', 14),
            fg=self.colors['fg'],
            bg=self.colors['bg']
        )
        self.turn_label.pack(side=tk.LEFT)

        self.turn_indicator = tk.Label(
            self.status_frame,
            text="X",
            font=('Arial', 14, 'bold'),
            fg=self.colors['x_color'],
            bg=self.colors['bg']
        )
        self.turn_indicator.pack(side=tk.LEFT, padx=(5, 0))

        # 游戏板框架
        board_frame = tk.Frame(main_frame, bg=self.colors['board_bg'])
        board_frame.pack(pady=(0, 30))

        # 创建按钮网格
        self.buttons = []
        for i in range(3):
            row = []
            for j in range(3):
                btn = tk.Button(
                    board_frame,
                    text="",
                    font=('Arial', 32, 'bold'),
                    width=4,
                    height=2,
                    bg=self.colors['button_bg'],
                    fg=self.colors['fg'],
                    activebackground='#7f8c8d',
                    bd=3,
                    relief='raised'
                )
                btn.grid(row=i, column=j, padx=5, pady=5)
                row.append(btn)
            self.buttons.append(row)

        # 控制面板
        control_frame = tk.Frame(main_frame, bg=self.colors['bg'])
        control_frame.pack()

        # 重新开始按钮
        restart_btn = tk.Button(
            control_frame,
            text="重新开始",
            font=('Arial', 12),
            bg='#e67e22',
            fg='white',
            activebackground='#d35400',
            padx=20,
            pady=10,
            command=self.restart_game
        )
        restart_btn.pack(side=tk.LEFT, padx=10)

        # AI先手按钮
        self.ai_first_var = tk.BooleanVar(value=False)
        ai_first_btn = tk.Checkbutton(
            control_frame,
            text="AI 先手",
            font=('Arial', 12),
            bg=self.colors['bg'],
            fg=self.colors['fg'],
            selectcolor=self.colors['bg'],
            variable=self.ai_first_var,
            command=self.toggle_ai_first
        )
        ai_first_btn.pack(side=tk.LEFT, padx=10)

        # 统计信息
        self.stats_label = tk.Label(
            main_frame,
            text="训练数据: 0 个状态",
            font=('Arial', 10),
            fg=self.colors['fg'],
            bg=self.colors['bg']
        )
        self.stats_label.pack(pady=(20, 0))

        # 加载动画
        self.loading_label = tk.Label(
            main_frame,
            text="",
            font=('Arial', 10),
            fg=self.colors['highlight'],
            bg=self.colors['bg']
        )
        self.loading_label.pack(pady=(10, 0))

    def bind_events(self):
        for i in range(3):
            for j in range(3):
                self.buttons[i][j].config(
                    command=lambda row=i, col=j: self.on_cell_click(row, col)
                )

    def update_display(self):
        # 更新按钮显示
        for i in range(3):
            for j in range(3):
                cell_value = self.game.state[i, j]
                if cell_value == BLACK:
                    self.buttons[i][j].config(text="X", fg=self.colors['x_color'])
                elif cell_value == WHITE:
                    self.buttons[i][j].config(text="O", fg=self.colors['o_color'])
                else:
                    self.buttons[i][j].config(text="", fg=self.colors['fg'])

        # 更新回合显示
        turn_text = "X (玩家)" if self.game.turn == BLACK else "O (AI)"
        color = self.colors['x_color'] if self.game.turn == BLACK else self.colors['o_color']
        self.turn_indicator.config(text=turn_text, fg=color)

        # 更新统计信息
        stats_text = f"训练数据: {len(self.game.model.table)} 个状态"
        self.stats_label.config(text=stats_text)

        # 检查游戏结束
        result = end_game(self.game.state)
        if result is not None:
            self.show_game_result(result)

    def on_cell_click(self, row, col):
        if self.game.state[row, col] != EMPTY:
            return

        # 玩家行动
        self.game.action((row, col))
        self.update_display()

        # 检查游戏是否结束
        if not self.check_game_over():
            # AI行动
            self.root.after(500, self.ai_move)

    def ai_move(self):
        if self.loading_label['text'] == "":
            self.loading_label.config(text="AI 思考中...")
            self.root.update()

        where = self.game.model.act(self.game.state, self.game.turn)
        self.game.action(where)
        self.update_display()
        self.loading_label.config(text="")

        self.check_game_over()

    def check_game_over(self):
        result = end_game(self.game.state)
        if result is not None:
            self.show_game_result(result)
            return True
        return False

    def show_game_result(self, result):
        black, draw, white = result

        if black:
            message = "玩家 (X) 获胜！"
        elif white:
            message = "AI (O) 获胜！"
        else:
            message = "平局！"

        messagebox.showinfo("游戏结束", message)

        # 高亮显示获胜线路
        self.highlight_winning_line()

        # 询问是否重新开始
        if messagebox.askyesno("再来一局？", "是否开始新游戏？"):
            self.restart_game()

    def highlight_winning_line(self):
        # 查找获胜线路（简化版，实际需要检查所有可能）
        # 这里只是一个示例，实际需要完整的获胜线路检测
        pass

    def restart_game(self):
        self.game.state = np.zeros((3, 3), dtype=np.int8)
        self.game.turn = WHITE if self.ai_first_var.get() else BLACK
        self.update_display()

        if self.game.turn == WHITE:
            self.root.after(500, self.ai_move)

    def toggle_ai_first(self):
        if not self.check_game_over():
            self.restart_game()

    def run(self):
        # 如果AI先手，开始游戏
        if self.ai_first_var.get():
            self.root.after(500, self.ai_move)

        self.root.mainloop()


def end_game(state):
    r0 = list(np.sum(state, axis=0))
    r1 = list(np.sum(state, axis=1))
    r2 = [np.trace(state)]
    r3 = [np.trace(np.flip(state, axis=1))]
    r = r0 + r1 + r2 + r3

    if 3 in r:
        return np.array([1, 0, 0])
    if -3 in r:
        return np.array([0, 0, 1])
    if len(np.argwhere(state == EMPTY)) == 0:
        return np.array([0, 1, 0])

    return None


def hash(state: np.ndarray):
    return tuple(state.reshape(9))


class Model:
    def __init__(self, epsilon=0.7, count=80000):
        self.filename = os.path.join(drl, 'model.pkl')
        self.table = self.load()
        self.epsilon = epsilon
        self.count = count

    def save(self):
        with open(self.filename, 'wb') as file:
            pickle.dump(self.table, file)

    def load(self) -> dict[tuple, np.ndarray]:
        if not os.path.exists(self.filename):
            return {}
        with open(self.filename, 'rb') as file:
            return pickle.load(file)

    def act(self, state, turn):
        return self.exploitation(state, turn)

    def exploration(self, state):
        wheres = np.argwhere(state == EMPTY)
        assert len(wheres) > 0
        where = random.choice(wheres)
        return tuple(where)

    def exploitation(self, state, turn):
        wheres = np.argwhere(state == EMPTY)
        assert len(wheres) > 0
        results = []
        for where in wheres:
            where = tuple(where)
            s = state.copy()
            s[where] = turn
            key = hash(s)
            if key not in self.table:
                continue
            p = (self.table[key][0] - self.table[key][2]) / sum(self.table[key]) * turn
            results.append((where, p))

        if not results:
            return self.exploration(state)

        result = sorted(results, key=lambda e: e[1], reverse=True)
        return result[0][0]

    def step(self, state, turn, chain: list):
        if random.random() < self.epsilon:
            where = self.exploration(state)
        else:
            where = self.exploitation(state, turn)

        state[where] = turn
        chain.append(hash(state))

        end = end_game(state)

        if end is None:
            return self.step(state, turn * -1, chain)

        for key in chain:
            self.table.setdefault(key, np.array([0, 0, 0]))
            self.table[key] += end

    def train(self, progress_callback=None):
        if len(self.table):
            if progress_callback:
                progress_callback("使用已训练模型")
            return

        state = np.zeros((3, 3), dtype=np.int8)
        turn = BLACK

        if progress_callback:
            progress_callback("开始训练AI...")

        for i in tqdm(range(self.count)):
            self.step(state.copy(), turn, [])
            if progress_callback and i % 1000 == 0:
                progress_callback(f"训练进度: {i}/{self.count}")

        self.save()
        if progress_callback:
            progress_callback("训练完成！")


class Game:
    def __init__(self, ui_callback=None):
        self.state = np.zeros((3, 3), dtype=np.int8)
        self.turn = BLACK
        self.model = Model()
        self.ui_callback = ui_callback

        # 在后台训练模型
        def train_in_background():
            self.model.train(self.ui_callback)
            if self.ui_callback:
                self.ui_callback("就绪")

        threading.Thread(target=train_in_background, daemon=True).start()

    def action(self, where):
        assert self.state[where] == EMPTY
        self.state[where] = self.turn
        self.turn *= -1


def main():
    def update_status(message):
        print(message)

    game = Game(update_status)
    ui = TicTacToeUI(game)
    ui.run()


if __name__ == "__main__":
    main()