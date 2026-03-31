from PIL import Image, ImageSequence
import os


def mirror_gif(input_path: str, output_path: str, mode: str = 'horizontal'):
    """
    对GIF进行镜像翻转处理
    :param input_path: 输入GIF路径
    :param output_path: 输出GIF路径
    :param mode: 翻转模式 [horizontal|vertical]
    """
    try:
        with Image.open(input_path) as img:
            # 验证是否为动态GIF
            if not getattr(img, "is_animated", False):
                raise ValueError("输入文件不是动态GIF")

            # 获取帧信息
            frames = []
            durations = []
            for frame in ImageSequence.Iterator(img):
                # 处理透明通道
                if frame.mode == 'P':
                    frame = frame.convert('RGBA')
                elif frame.mode == 'RGB':
                    frame = frame.convert('RGBA')

                # 执行镜像翻转
                flipped = _flip_frame(frame, mode)

                frames.append(flipped)
                durations.append(frame.info.get('duration', 100))  # 默认100ms

            # 保存新GIF
            save_params = {
                'save_all': True,
                'append_images': frames[1:],
                'duration': durations,
                'loop': img.info.get('loop', 0),
                'transparency': 0,
                'disposal': 2
            }

            if frames[0].mode == 'RGBA':
                save_params['transparency'] = frames[0].getpixel((0, 0))[3]

            frames[0].save(
                output_path,
                format='GIF',
                **save_params
            )

            print(f"成功生成镜像GIF: {os.path.abspath(output_path)}")
            print(f"翻转模式: {mode} | 总帧数: {len(frames)}")

    except Exception as e:
        print(f"处理失败: {str(e)}")
        raise


def _flip_frame(frame: Image.Image, mode: str) -> Image.Image:
    """ 执行单帧翻转 """
    if mode == 'horizontal':
        return frame.transpose(Image.FLIP_LEFT_RIGHT)
    elif mode == 'vertical':
        return frame.transpose(Image.FLIP_TOP_BOTTOM)
    else:
        raise ValueError("不支持的翻转模式，请选择 horizontal 或 vertical")


if __name__ == "__main__":
    # 使用示例
    mirror_gif(
        input_path="蜘蛛左爬.gif",  # 输入文件路径
        output_path="蜘蛛右爬.gif",  # 输出文件路径
        mode="horizontal"  # 可选 horizontal 或 vertical
    )
