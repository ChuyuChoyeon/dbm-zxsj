import sys
import traceback
import time

# 自动化调试脚本：捕获异常、打印堆栈、记录关键变量

def run_with_debug(main_func, *args, **kwargs):
    """
    自动运行主函数，捕获所有异常并输出详细调试信息。
    """
    try:
        print(f"[DEBUG] 程序启动时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        result = main_func(*args, **kwargs)
        print("[DEBUG] 程序正常结束。")
        return result
    except Exception as e:
        print("[ERROR] 捕获到未处理异常：", e)
        print("[ERROR] 异常类型：", type(e))
        print("[ERROR] 异常详细堆栈如下：")
        traceback.print_exc()
        # 可扩展：记录关键变量、写入日志文件等
        with open("debug_error.log", "a", encoding="utf-8") as f:
            f.write(f"\n[DEBUG] {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            traceback.print_exc(file=f)
        sys.exit(1)

if __name__ == "__main__":
    # 自动导入main.py中的main函数
    try:
        from main import main
    except ImportError:
        print("[ERROR] 无法导入main.py中的main函数，请检查main.py文件。")
        sys.exit(1)
    run_with_debug(main)