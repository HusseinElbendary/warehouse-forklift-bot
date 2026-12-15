
#include <cmath>
#include <map>
#include <string>
#include <vector>

#include "geometry_msgs/msg/twist.hpp"
#include "rclcpp/rclcpp.hpp"
#include "tf2_msgs/msg/tf_message.hpp"


struct Pose2D
{
  double x, y, yaw;
};

struct Obstacle
{
  std::string name;
  std::string pattern;   // "line" or "circle"
  double speed;          // m/s
  double distance;       // line: length of one leg, m
  double radius;         // circle: radius, m
  double active_time = 0.0;  // pattern clock, paused while stopped
  rclcpp::Publisher<geometry_msgs::msg::Twist>::SharedPtr pub;
};

class MovingObstaclesDriver : public rclcpp::Node
{
public:
  MovingObstaclesDriver()
  : Node("moving_obstacles_driver")
  {
    robot_name_ = declare_parameter<std::string>("robot_name", "forklift_bot");
    clearance_ = declare_parameter<double>("clearance", 1.35);
    lookahead_ = declare_parameter<double>("lookahead", 1.5);
    const auto names = declare_parameter<std::vector<std::string>>(
      "obstacles", std::vector<std::string>{});

    for (const auto & name : names) {
      Obstacle ob;
      ob.name = name;
      ob.pattern = declare_parameter<std::string>(name + ".pattern", "line");
      ob.speed = declare_parameter<double>(name + ".speed", 0.5);
      ob.distance = declare_parameter<double>(name + ".distance", 2.0);
      ob.radius = declare_parameter<double>(name + ".radius", 1.0);
      ob.pub = create_publisher<geometry_msgs::msg::Twist>("/model/" + name + "/cmd_vel", 10);
      if (ob.pattern != "line" && ob.pattern != "circle") {
        RCLCPP_WARN(get_logger(), "%s: unknown pattern '%s', it will not move",
          name.c_str(), ob.pattern.c_str());
      }
      obstacles_.push_back(ob);
    }

    pose_sub_ = create_subscription<tf2_msgs::msg::TFMessage>(
      "/obstacles/world_poses", 10,
      std::bind(&MovingObstaclesDriver::on_poses, this, std::placeholders::_1));

    // Timer on the node clock, so it follows /clock when use_sim_time is true
    timer_ = rclcpp::create_timer(this, get_clock(), rclcpp::Duration::from_seconds(0.1),
        std::bind(&MovingObstaclesDriver::tick, this));
  }

private:
  void on_poses(const tf2_msgs::msg::TFMessage & msg)
  {
    for (const auto & tf : msg.transforms) {
      const auto & q = tf.transform.rotation;
      const double yaw = std::atan2(
        2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z));
      poses_[tf.child_frame_id] = {tf.transform.translation.x, tf.transform.translation.y, yaw};
    }
  }

  bool robot_in_path(const Obstacle & ob, double vx) const
  {
    const auto o = poses_.find(ob.name);
    const auto r = poses_.find(robot_name_);
    if (vx == 0.0 || o == poses_.end() || r == poses_.end()) {
      return false;
    }
    const double heading = vx > 0.0 ? o->second.yaw : o->second.yaw + M_PI;
    const double dx = r->second.x - o->second.x;
    const double dy = r->second.y - o->second.y;
    const double ahead = dx * std::cos(heading) + dy * std::sin(heading);
    const double side = -dx * std::sin(heading) + dy * std::cos(heading);
    return ahead > -clearance_ && ahead < lookahead_ + clearance_ && std::abs(side) < clearance_;
  }

  void tick()
  {
    const double now = get_clock()->now().seconds();
    if (now == 0.0) {
      return;  // sim clock not running yet
    }
    const double dt = last_ < 0.0 ? 0.0 : now - last_;
    last_ = now;

    if (!warned_ && now > 5.0 && poses_.find(robot_name_) == poses_.end()) {
      RCLCPP_WARN(get_logger(),
        "No Gazebo pose for robot '%s' yet: obstacles will not stop for it",
        robot_name_.c_str());
      warned_ = true;
    }

    for (auto & ob : obstacles_) {
      double vx = 0.0, wz = 0.0;
      if (ob.pattern == "line") {
        const double leg = ob.distance / ob.speed;  // seconds per leg
        vx = static_cast<long>(ob.active_time / leg) % 2 == 0 ? ob.speed : -ob.speed;
      } else if (ob.pattern == "circle") {
        vx = ob.speed;
        wz = ob.speed / ob.radius;
      }

      geometry_msgs::msg::Twist cmd;  // zero = stopped
      if (!robot_in_path(ob, vx)) {
        cmd.linear.x = vx;
        cmd.angular.z = wz;
        ob.active_time += dt;
      }
      ob.pub->publish(cmd);
    }
  }

  std::string robot_name_;
  double clearance_, lookahead_;
  double last_ = -1.0;
  bool warned_ = false;
  std::vector<Obstacle> obstacles_;
  std::map<std::string, Pose2D> poses_;
  rclcpp::Subscription<tf2_msgs::msg::TFMessage>::SharedPtr pose_sub_;
  rclcpp::TimerBase::SharedPtr timer_;
};

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<MovingObstaclesDriver>());
  rclcpp::shutdown();
  return 0;
}
