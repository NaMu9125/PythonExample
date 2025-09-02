import pyspark
from pyspark.sql import SparkSession
import time


# Create a SparkSession
spark = SparkSession.builder.appName("MySQL JDBC Example").getOrCreate()
# Set the Spark log level to DEBUG
spark.sparkContext.setLogLevel("DEBUG")

def task():
    ds = spark.readStream.format("jdbc").options(
        url="jdbc:mysql://localhost:13306/zabbix",
        user="zabbix",
        password="vkvkdi&*90",
        driver="com.mysql.jdbc.Driver",
        table="history",
    ).load()

    # Write the DataFrame to a file
    ds.writeStream.format("json")\
        .mode("append")\
        .option("checkpointLocation", "/tmp/spark/checkpoints")\
        .outputMode("append")\
        .start("/mnt/d/Work/output/history.json")

    ds.awaitTermination()

spark.scheduleAtFixedRate(task, 10, 1)
# Stop the SparkSession
spark.stop()
