from PIL import Image, ImageSequence
import os


def split_gif_frames(gif_path: str, output_dir: str = "output_frames", format: str = "PNG"):
    """
    将GIF分解为单独帧图片
    :param gif_path: 输入的GIF文件路径
    :param output_dir: 输出目录路径（自动创建）
    :param format: 输出图片格式（支持PNG/JPEG等）
    """
    try:
        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)

        with Image.open(gif_path) as gif:
            # 验证是否为动态GIF
            if not getattr(gif, "is_animated", False):
                raise ValueError("这不是动态GIF文件")

            print(f"正在处理：{gif_path}")
            print(f"总帧数：{gif.n_frames}")
            print(f"尺寸：{gif.size} 模式：{gif.mode}")

            # 逐帧处理
            for i, frame in enumerate(ImageSequence.Iterator(gif)):
                # 将调色板模式转换为RGBA
                if frame.mode == "P":
                    frame = frame.convert("RGBA")


                # 生成输出路径
                output_path = os.path.join(output_dir, f"frame_{i:03d}.{format.lower()}")

                # 保存为指定格式
                frame.save(output_path, format=format)
                print(f"已保存：{output_path}")

    except Exception as e:
        print(f"处理失败：{str(e)}")
        raise


if __name__ == "__main__":
    # 使用示例
    input_gif = "gif/旧版/蜘蛛右爬.gif"  # 输入文件路径
    split_gif_frames(input_gif, format="PNG")
