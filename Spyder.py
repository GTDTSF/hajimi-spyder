import math
import random
import threading
import time

import keyboard

from PyQt5.QtWidgets import QApplication, QLabel, QWidget, QDesktopWidget, QMenu, qApp, QGraphicsOpacityEffect, \
    QHBoxLayout, QLineEdit, QPushButton, QVBoxLayout, QDialog
from PyQt5.QtGui import QMovie, QCursor, QPainter, QColor, QPen, QBrush, QDoubleValidator
from PyQt5.QtCore import Qt, QTimer, QPoint, QPointF, QRect, pyqtSignal, QObject
import sys
import images


class Spyder(QWidget):
    GIF_RIGHT = ":gif/蜘蛛右爬.gif"
    GIF_LEFT = ":gif/蜘蛛左爬.gif"
    GIF_STOP = ":gif/蜘蛛停顿.gif"

    # 动画参数配置
    MOVE_INTERVAL = 5  # 移动更新间隔(ms)
    MAX_SPEED = 7.0  # 最大移动速度(像素/帧)
    MIN_SPEED = 2.0  # 最大移动速度(像素/帧)
    DIR_CHANGE_TIME = 2000  # 方向改变间隔(ms)

    # 新增物理参数
    FRICTION = 0.95  # 地面摩擦力
    TURN_FORCE = 0.3  # 随机转向力

    PARAMETERS = {
        "MAX_SPEED": "最大速度",
        "MIN_SPEED": "最小速度",
        "FRICTION": "速度倍率",
        "TURN_FORCE": "转向力度",
    }

    def __init__(self):
        super().__init__()
        # 动画控制变量
        self.speed_x = 0
        self.speed_y = 0
        self.direction = 0  # :静止 # 1:右, -1:左
        self.is_moving = False
        self.mouse_pressed = False

        self.init_ui()
        self.init_animation()
        # self.center_window()

        self.velocity = QPointF(0, 0)
        self.acceleration = QPointF(0, 0)
        self.steering_force = QPointF(0, 0)

        self.stop_move = False

        self.movement_area = None  # 存储活动区域
        self.default_screen_rect = QDesktopWidget().screenGeometry(QDesktopWidget().screenNumber(self))  # 默认全屏区域

        self.params = {
            "MAX_SPEED": self.MAX_SPEED,
            "MIN_SPEED": self.MIN_SPEED,
            "FRICTION": self.FRICTION,
            "TURN_FORCE": self.TURN_FORCE,
        }

        self.initialized = False
        self.init_global_hotkey()

        self.hotkey_signals = HotkeySignals()
        self.hotkey_signals.hotkey_triggered.connect(self.switch_move)
        self.start_hotkey_listener()
    def init_ui(self):
        """初始化界面"""
        # 创建透明背景窗口
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)

        # 添加动画
        self.label = QLabel(self)
        self.movie = QMovie(self.GIF_STOP)
        self.label.setMovie(self.movie)
        self.movie.start()
        self.resize(100, 100)
        self.label.resize(100, 100)
        self.label.setScaledContents(True)

        # 增加右键菜单
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_menu)

        # 区域选择可视化
        self.selection_label = QLabel(self)
        self.selection_label.setStyleSheet("background-color: rgba(255, 255, 0, 50);")
        self.selection_label.hide()

    def start_hotkey_listener(self):
        # 创建子线程监听热键
        def hotkey_thread():

            keyboard.add_hotkey('ctrl+alt+e', lambda: self.hotkey_signals.hotkey_triggered.emit())

        thread = threading.Thread(target=hotkey_thread, daemon=True)
        thread.start()

    def init_global_hotkey(self):
        """初始化全局退出快捷键"""
        try:
            # 注册Ctrl+Alt+Q组合键e
            keyboard.add_hotkey('ctrl+alt+q', qApp.quit)
            # keyboard.add_hotkey('ctrl+alt+e',self.switch_move)
        except Exception as e:
            print(f"快捷键注册失败: {e}")

    def conditional_show(self):
        """条件显示方法"""
        if not self.initialized:
            # 首次显示前必须完成设置
            success = self.show_settings_dialog()
            if success:
                self.show()
                self.initialized = True
            else:
                self.close()
        else:
            self.show()

    def init_animation(self):
        # 设置移动间隔
        self.move_timer = QTimer(self)
        self.move_timer.timeout.connect(self.update_position)
        self.move_timer.start(self.MOVE_INTERVAL)
        # 设置转向间隔
        self.dir_timer = QTimer(self)
        self.dir_timer.timeout.connect(self.random_direction)
        self.DIR_CHANGE_TIME = random.randint(100, 500)
        self.dir_timer.start(self.DIR_CHANGE_TIME)

    def switch_gif(self):
        # 切换GIF动画
        gif_path = self.GIF_RIGHT if self.direction == 1 else self.GIF_LEFT
        if self.movie.fileName() != gif_path:
            self.movie.stop()
            self.movie.setFileName(gif_path)
            self.movie.start()

    def random_direction(self):
        """生成随机转向力"""
        # 产生环形分布的随机力
        angle = random.uniform(0, 2 * math.pi)
        force_magnitude = random.uniform(0, self.TURN_FORCE)

        self.steering_force = QPointF(
            force_magnitude * math.cos(angle),
            force_magnitude * math.sin(angle)
        )

    def apply_boundary_forces(self, screen_rect):

        margin = 10  # 边界检测余量
        elastic = 0.85  # 提高弹性系数
        min_bounce_speed = 0.5  # 新增最小反弹速度

        win_rect = self.geometry()
        new_pos = win_rect.topLeft()
        velocity_adjusted = False

        # 水平边界碰撞处理（改进版）
        if win_rect.left() <= (screen_left := screen_rect.left()):
            # 动态弹性系数：速度越快保留越多能量
            dynamic_elastic = min(0.95, elastic + self.velocity.x() ** 2 * 0.001)
            new_vx = abs(self.velocity.x()) * dynamic_elastic
            self.velocity.setX(max(new_vx, min_bounce_speed))  # 保证最小反弹速度
            new_pos.setX(screen_left + 1)  # 留出1像素避免完全贴合
            velocity_adjusted = True
        elif win_rect.right()+1 >= (screen_right := screen_rect.right()):
            dynamic_elastic = min(0.95, elastic + self.velocity.x() ** 2 * 0.001)
            new_vx = -abs(self.velocity.x()) * dynamic_elastic
            self.velocity.setX(min(new_vx, -min_bounce_speed))
            new_pos.setX(screen_right - self.width() - 1)
            velocity_adjusted = True

        # 垂直边界碰撞处理（同理）
        if win_rect.top() <= (screen_top := screen_rect.top()):
            dynamic_elastic = min(0.95, elastic + self.velocity.y() ** 2 * 0.001)
            new_vy = abs(self.velocity.y()) * dynamic_elastic
            self.velocity.setY(max(new_vy, min_bounce_speed))
            new_pos.setY(screen_top + 1)
            velocity_adjusted = True
        elif win_rect.bottom()+1 >= (screen_bottom := screen_rect.bottom()):
            dynamic_elastic = min(0.95, elastic + self.velocity.y() ** 2 * 0.001)
            new_vy = -abs(self.velocity.y()) * dynamic_elastic
            self.velocity.setY(min(new_vy, -min_bounce_speed))
            new_pos.setY(screen_bottom - self.height() - 1)
            velocity_adjusted = True

        # 仅在发生碰撞时修正位置
        if velocity_adjusted:
            self.move(new_pos)

        # 斥力系统改进
        boundary_force = QPointF(0, 0)
        safe_margin = margin * 2  # 斥力作用范围扩大

        # 水平斥力（平滑过渡）
        left_dist = win_rect.left() - screen_rect.left()
        right_dist = screen_rect.right() - win_rect.right()
        if left_dist < safe_margin:
            boundary_force.setX((safe_margin - left_dist) ** 2 * 0.02)
        elif right_dist < safe_margin:
            boundary_force.setX(-(safe_margin - right_dist) ** 2 * 0.02)

        # 垂直斥力
        top_dist = win_rect.top() - screen_rect.top()
        bottom_dist = screen_rect.bottom() - win_rect.bottom()
        if top_dist < safe_margin:
            boundary_force.setY((safe_margin - top_dist) ** 2 * 0.02)
        elif bottom_dist < safe_margin:
            boundary_force.setY(-(safe_margin - bottom_dist) ** 2 * 0.02)

        # 应用斥力前速度检查
        current_speed = math.hypot(self.velocity.x(), self.velocity.y())
        if current_speed > 0.1:  # 仅在有效运动时施加斥力
            self.acceleration += boundary_force / max(1, current_speed * 0.5)  # 速度相关阻尼

    def update_position(self):
        # 获取当前屏幕信息
        # current_screen = QDesktopWidget().screenNumber(self)
        # screen_rect = QDesktopWidget().screenGeometry(current_screen)

        """更新位置时考虑移动区域限制"""
        current_area = self.movement_area if self.movement_area else self.default_screen_rect
        # 物理系统更新
        self.update_physics(current_area)
        self.apply_boundary_forces(current_area)

        # 计算新位置时使用有效区域
        new_pos = self.pos() + self.velocity.toPoint()
        new_pos.setX(max(current_area.left(), min(new_pos.x(), current_area.right() - self.width())))
        new_pos.setY(max(current_area.top(), min(new_pos.y(), current_area.bottom() - self.height())))

        self.move(new_pos)

        # 更新方向显示
        if abs(self.velocity.x()) > 0.1:  # 添加速度阈值防止微小抖动
            new_dir = 1 if self.velocity.x() > 0 else -1
            if new_dir != self.direction:
                self.direction = new_dir
                self.switch_gif()

    def update_physics(self, screen_rect):
        """物理系统更新"""
        self.acceleration += self.steering_force

        # 速度更新（包含摩擦力）
        self.velocity = (self.velocity + self.acceleration) * self.FRICTION

        # 限制最大速度
        speed = math.hypot(self.velocity.x(), self.velocity.y())
        if speed > self.MAX_SPEED:
            scale = self.MAX_SPEED / speed
            self.velocity *= scale

        # 限制最小速度
        if speed != 0 and speed < self.MIN_SPEED:
            scale = self.MIN_SPEED / speed
            self.velocity *= scale

        # 重置加速度
        self.acceleration *= 0

    # 鼠标事件处理
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButtosn:
            self.mouse_pressed = True
            self.old_pos = event.globalPos()
            self.press_global_pos = event.globalPos()  # 记录按下的位置
            self.dragging = False  # 初始化拖拽标志

    def mouseMoveEvent(self, event):
        if self.mouse_pressed:
            current_pos = event.globalPos()
            if not self.dragging:
                delta = current_pos - self.press_global_pos
                if abs(delta.x()) > 3 or abs(delta.y()) > 3:
                    self.dragging = True  # 标记为拖拽

            new_pos = event.globalPos()
            delta = new_pos - self.old_pos
            self.move(self.pos() + delta)
            self.old_pos = new_pos

            self.move_timer.stop()  # 拖拽时暂停自动移动

    def switch_move(self):
        if self.stop_move == False:
            print("移动")
            self.move_timer.stop()
            self.stop_move = True

            gif_path = self.GIF_STOP
            if self.movie.fileName() != gif_path:
                self.movie.stop()
                self.movie.setFileName(gif_path)
                self.movie.start()

        else:
            print("暂停")
            self.move_timer.start()  # 恢复自动移动
            print("定时器线程:", threading.current_thread())  # 应为主线程
            self.stop_move = False

    def mouseReleaseEvent(self, event):
        # 单击事件，切换stop_move的值
        if event.button() == Qt.LeftButton:
            if self.dragging == False:
                if self.stop_move == False:
                    self.move_timer.stop()
                    self.stop_move = True

                    gif_path = self.GIF_STOP
                    if self.movie.fileName() != gif_path:
                        self.movie.stop()
                        self.movie.setFileName(gif_path)
                        self.movie.start()

                else:
                    self.move_timer.start()  # 恢复自动移动
                    self.stop_move = False
            else:
                # 拖拽事件操作，固定stop_move的值
                self.move_timer.stop()  # 拖拽时暂停自动移动
                self.stop_move = True

                gif_path = self.GIF_STOP
                if self.movie.fileName() != gif_path:
                    self.movie.stop()
                    self.movie.setFileName(gif_path)
                    self.movie.start()

    def show_menu(self, pos):
        """右键菜单"""
        menu = QMenu()
        quit_action = menu.addAction("💀 消灭这只蜘蛛")
        area_action = menu.addAction("🗺️ 设置活动区域")
        clear_action = menu.addAction("🗑️ 清除活动区域")
        settings_action = menu.addAction("⚙ 参数设置")

        quit_action.triggered.connect(qApp.quit)
        area_action.triggered.connect(self.enter_selection_mode)
        clear_action.triggered.connect(self.clear_movement_area)
        settings_action.triggered.connect(self.show_settings_dialog)
        menu.exec_(QCursor.pos())

    def show_settings_dialog(self):
        """显示带输入框的设置窗口"""
        dialog = SettingsDialog(self.params, self.PARAMETERS, self)
        dialog.setWindowModality(Qt.ApplicationModal)  # 设置为模态对话框

        # 根据对话框结果处理
        if dialog.exec_() == QDialog.Accepted:
            # 应用新参数
            new_params = dialog.get_values()
            for key in self.params:
                try:
                    self.params[key] = float(new_params[key])
                    setattr(self, key, float(new_params[key]))
                except ValueError:
                    pass
            return True
        else:
            return False  # 用户取消或关闭对话框

    def clear_movement_area(self):
        """清除区域限制"""
        self.movement_area = None

    def enter_selection_mode(self):
        print("设置移动区域，待完善")
        """进入区域选择模式"""
        self.selection_overlay = SelectionOverlay()
        self.selection_overlay.area_selected.connect(self.handle_area_selected)
        self.selection_overlay.show()

    def handle_area_selected(self, rect):
        """处理新选择的区域"""
        print(f"New movement area: {rect.getCoords()}")
        if rect.width() < 50 or rect.height() < 50:  # 最小区域限制
            return

        # 更新活动区域并调整位置
        self.movement_area = rect
        self.update_position()

class SelectionOverlay(QWidget):
    area_selected = pyqtSignal(QRect)

    def __init__(self, parent=None):
        super().__init__(parent)
        # 关键窗口标志设置
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WA_NoSystemBackground)  # 禁用系统背景绘制
        self.setAttribute(Qt.WA_TranslucentBackground)  # 允许自定义透明度
        self.setAttribute(Qt.WA_TransparentForMouseEvents, False)  # 允许接收鼠标事件

        # 设置覆盖整个屏幕
        screen_geo = QApplication.desktop().screenGeometry()
        self.setGeometry(screen_geo)
        self.setFixedSize(screen_geo.size())

        # 初始化绘图参数
        self.start_point = None
        self.end_point = None
        self.dragging = False

        # 调色方案（半透明深灰背景）
        self.overlay_color = QColor(40, 40, 40, 50)  # 半透明层（alpha=50）
        self.border_color = QColor(255, 255, 255, 220)
        self.text_color = QColor(255, 255, 255, 200)

        # 鼠标追踪和焦点设置
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)

    def paintEvent(self, event):
        # 绘制半透明遮罩层
        painter = QPainter(self)
        painter.fillRect(self.rect(), self.overlay_color)  # 填充半透明背景

        # 绘制选择框（仅在拖动时）
        if self.dragging and self.start_point and self.end_point:
            rect = QRect(self.start_point, self.end_point).normalized()

            # 绘制半透明选择区域
            painter.setBrush(QBrush(QColor(255, 255, 255, 30)))  # 区域半透明白色
            painter.setPen(QPen(self.border_color, 2, Qt.SolidLine))
            painter.drawRect(rect)

    def mousePressEvent(self, event):
        self.start_point = event.pos()
        self.end_point = event.pos()
        self.dragging = True
        self.update()

    def mouseMoveEvent(self, event):
        if self.dragging:
            self.end_point = event.pos()
            self.update()

    def mouseReleaseEvent(self, event):
        self.dragging = False
        rect = QRect(self.start_point, self.end_point).normalized()
        self.area_selected.emit(rect)
        self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()


# 添加新的设置窗口类
class SettingsDialog(QDialog):
    def __init__(self, params, param_names, parent=None):
        super().__init__(parent)
        self.setWindowTitle("蜘蛛参数设置")
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        # 创建布局
        layout = QVBoxLayout()
        self.inputs = {}

        # 为每个参数创建输入行
        for key in params:
            hbox = QHBoxLayout()
            label = QLabel(param_names[key] + ":")
            input_field = QLineEdit(str(params[key]))
            input_field.setValidator(QDoubleValidator(0.0, 100.0, 2, self))
            self.inputs[key] = input_field

            hbox.addWidget(label)
            hbox.addWidget(input_field)
            layout.addLayout(hbox)

        # 添加确认按钮
        btn_confirm = QPushButton("应用设置")
        btn_confirm.clicked.connect(self.accept)
        layout.addWidget(btn_confirm)

        self.setLayout(layout)
        self.resize(300, 200)

    def get_values(self):
        """获取输入值"""
        return {key: self.inputs[key].text() for key in self.inputs}

class HotkeySignals(QObject):
    hotkey_triggered = pyqtSignal()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)  # 添加此行
    pet = Spyder()

    # 直接进入条件显示流程
    pet.conditional_show()

    # 立即检查窗口状态
    if not pet.isVisible():
        sys.exit(0)  # 直接退出不进入事件循环

    sys.exit(app.exec_())
