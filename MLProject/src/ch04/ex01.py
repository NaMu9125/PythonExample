import tensorflow as tf
import tensorflow_datasets as tfds

mnist_data, info = tfds.load("fashion_mnist", split="train", with_info="true")

for item in mnist_data.take(1):
    print(type(item))
    print(item.keys())
    print(type(item["image"]))
    print(item["image"])

assert isinstance(mnist_data, tf.data.Dataset)
print(type(mnist_data))
print(info)