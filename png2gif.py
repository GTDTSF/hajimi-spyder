from PIL import Image
import os


def create_gif_from_frames(
        frame_folder: str,
        output_path: str,
        duration: int = 100,
        loop: int = 0,
        optimize: bool = True
):
    """
    将图片帧序列合并为GIF动画
    :param frame_folder: 包含有序帧图片的文件夹路径
    :param output_path: 输出的GIF文件路径
    :param duration: 每帧持续时间（毫秒）
    :param loop: 循环次数（0表示无限循环）
    :param optimize: 是否启用压缩优化
    """
    try:
        # 获取排序后的帧文件列表
        frame_files = sorted(
            [f for f in os.listdir(frame_folder) if f.endswith(('.png', '.jpg', '.jpeg'))],
            key=lambda x: int(x.split('_')[1].split('.')[0])
        )

        if not frame_files:
            raise ValueError("未找到有效图片帧")

        # 读取所有帧并转换为RGBA模式
        frames = []
        for file in frame_files:
            frame_path = os.path.join(frame_folder, file)
            with Image.open(frame_path) as img:
                if img.mode != 'RGBA':
                    img = img.convert('RGBA')
                frames.append(img.copy())

        # 获取首帧作为基础尺寸
        first_frame = frames[0]

        # 保存为GIF（处理透明通道）
        first_frame.save(
            output_path,
            format='GIF',
            append_images=frames[1:],
            save_all=True,
            duration=duration,
            loop=loop,
            transparency=0,  # 指定透明色索引
            disposal=2,  # 恢复背景设置
            optimize=optimize
        )

        print(f"成功生成GIF：{output_path}")
        print(f"参数：{len(frames)}帧 | 单帧时长 {duration}ms | 循环次数 {'无限' if loop == 0 else loop}")

    except Exception as e:
        print(f"生成失败：{str(e)}")
        raise


if __name__ == "__main__":
    # 使用示例
    create_gif_from_frames(
        frame_folder="output_frames",  # 修改为你的帧目录
        output_path="蜘蛛右爬.gif",
        duration=30,  # 每帧显示50ms（20帧/秒）
        loop=0  # 无限循环
    )
