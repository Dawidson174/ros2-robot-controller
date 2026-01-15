import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
import cv2
import numpy as np

class VisualController(Node):
    def __init__(self):
        super().__init__('visual_controller')
        
        self.publisher_ = self.create_publisher(Twist, '/turtle1/cmd_vel', 10)
        self.cap = cv2.VideoCapture(1)
        
        self.timer = self.create_timer(0.033, self.timer_callback)
        
        self.cmd = Twist()
        self.aruco_mode = False
        
        self.aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
        self.aruco_params = cv2.aruco.DetectorParameters()
        
        try:
            self.aruco_detector = cv2.aruco.ArucoDetector(self.aruco_dict, self.aruco_params)
            self.use_new_api = True
        except AttributeError:
            self.use_new_api = False

        self.get_logger().info("Interface started. Press 'a' for ArUco mode.")

    def timer_callback(self):
        ret, frame = self.cap.read()
        if not ret:
            return

        height, width, _ = frame.shape
        center_y = height // 2

        cv2.line(frame, (0, center_y), (width, center_y), (0, 255, 0), 2)

        if self.aruco_mode:
            if self.use_new_api:
                corners, ids, rejected = self.aruco_detector.detectMarkers(frame)
            else:
                corners, ids, rejected = cv2.aruco.detectMarkers(frame, self.aruco_dict, parameters=self.aruco_params)

            if ids is not None:
                cv2.aruco.drawDetectedMarkers(frame, corners, ids)
                c = corners[0][0]
                marker_y = int((c[0][1] + c[2][1]) / 2)
                
                if marker_y < center_y:
                    self.cmd.linear.x = 1.0
                    cv2.putText(frame, "ARUCO: FORWARD", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                else:
                    self.cmd.linear.x = -1.0
                    cv2.putText(frame, "ARUCO: BACKWARD", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            else:
                self.cmd.linear.x = 0.0
        
        self.publisher_.publish(self.cmd)

        mode_text = "MODE: ARUCO" if self.aruco_mode else "MODE: MOUSE"
        cv2.putText(frame, mode_text, (10, height - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.imshow("Robot Control Interface", frame)
        cv2.setMouseCallback("Robot Control Interface", self.mouse_callback, param=center_y)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            rclpy.shutdown()
        elif key == ord('a'):
            self.aruco_mode = not self.aruco_mode
            self.get_logger().info(f"ArUco Mode: {self.aruco_mode}")

    def mouse_callback(self, event, x, y, flags, center_y):
        if self.aruco_mode: return

        if event == cv2.EVENT_LBUTTONDOWN:
            if y < center_y:
                self.cmd.linear.x = 1.0
            else:
                self.cmd.linear.x = -1.0
        elif event == cv2.EVENT_LBUTTONUP:
            self.cmd.linear.x = 0.0

def main(args=None):
    rclpy.init(args=args)
    node = VisualController()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()

if __name__ == '__main__':
    main()
