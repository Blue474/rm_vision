#!/bin/python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from sensor_msgs.msg import CameraInfo
from geometry_msgs.msg import TransformStamped
from tf2_ros.static_transform_broadcaster import StaticTransformBroadcaster

from std_msgs.msg import String
import cv2
from cv_bridge import CvBridge
import math

import os
import yaml
from ament_index_python.packages import get_package_share_directory


class MinimalPublisher(Node):

    def __init__(self):
        
        
        super().__init__('minimal_publisher')
        self.publisherImg_ = self.create_publisher(Image, 'image_raw', 10)
        self.publisherCamData_ = self.create_publisher(CameraInfo, 'camera_info', 10)
        self.subscriber_TF_static = self.create_subscription(TransformStamped,"tf_static",self.transformCallback,2)
        self.publisherTF = self.create_publisher(TransformStamped, 'tf', 10)
        #self.publisherTF_static = self.create_publisher(TransformStamped, 'tf_static', 10) potentially unnecessary
        # due to some starting config somewhere generating the static transform for us
        self.cap = cv2.VideoCapture("/ros_ws/TestData/spinning_and_moving_target.avi")

        fps = self.cap.get(cv2.CAP_PROP_FPS)
        fps = fps if fps > 0 else 30.0
        timer_period = 1.0 / fps

        self.timer = self.create_timer(timer_period, self.timer_callback)

        
        self.bridge = CvBridge()
        if not self.cap.isOpened():
            print("Error: Could not open video file.")
            exit()

        pkg_share = get_package_share_directory('rv_debug')
        self.yaml_path = os.path.join(pkg_share, 'config', 'fake_cam.yaml')

    def transformCallback(self,msg):# Remove and replace if you intend on feeding actual transform data to the system
        TF = msg
        self.publisherTF.publish(msg)

    def timer_callback(self):
        with open(self.yaml_path, 'r') as f:
            config = yaml.safe_load(f)

        ret, frame = self.cap.read()

        if not ret:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0) # Rewind to start
            ret, frame = self.cap.read()
            if not ret:
                return

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        msg = self.bridge.cv2_to_imgmsg(rgb_frame, encoding='rgb8')
        info_msg = CameraInfo()
        

        h,w,_ = frame.shape
        
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = "camera_optical_frame"
        msg.height = h
        msg.width = w
        msg.encoding = "rgb8"
        msg.step = w*3

        info_msg.header = msg.header
        info_msg.height = h
        info_msg.width = w

        # all the camera calibration stuff is ai generated. I have no idea how lenses works lol
        info_msg.distortion_model = "plumb_bob"
        info_msg.d = config["camera_matrix"]["data"]
        info_msg.r = config["rectification_matrix"]["data"]
        temp = config["projection_matrix"]["data"]
        info_msg.k = [
            temp[0],  temp[1], temp[2],
            temp[4], temp[5],  temp[6],
            temp[8], temp[9], temp[10]
        ]
        info_msg.p = config["projection_matrix"]["data"]
        
        self.publisherImg_.publish(msg)
        self.publisherCamData_.publish(info_msg)


def main(args=None):
    rclpy.init(args=args)

    minimal_publisher = MinimalPublisher()

    rclpy.spin(minimal_publisher)

    # Destroy the node explicitly
    # (optional - otherwise it will be done automatically
    # when the garbage collector destroys the node object)
    minimal_publisher.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()