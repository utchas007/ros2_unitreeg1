import sys
if sys.prefix == 'C:\\pixi_ws\\.pixi\\envs\\default':
    sys.real_prefix = sys.prefix
    sys.prefix = sys.exec_prefix = 'C:\\Users\\pc\\Desktop\\ros2_unitree\\warehouse_robot_ws\\install\\warehouse_humanoid'
