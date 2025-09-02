import pyspark
from pyspark.sql import SparkSession
import time

# Create a SparkSession
spark = SparkSession.builder.appName("MySQL JDBC Example").getOrCreate()

# Set the Spark log level to DEBUG
spark.sparkContext.setLogLevel("DEBUG")

start_time = time.time()
# Create a DataFrame from the MySQL table
df = spark.read.format("jdbc")\
    .option("url", "jdbc:mysql://localhost:3306/zabbix")\
    .option("dbtable","history")\
    .option("user", "zabbix")\
    .option("password", "vkvkdi&*90")\
    .load()

# Write the DataFrame to a file
#df.write.format("json").mode("overwrite").save("/mnt/d/Work/output/history.json")
df.write.format("json").mode("append").option("checkpointLocation", "/tmp/spark/checkpoints").save("/mnt/d/Work/output/history.json")

end_time = time.time()

print("Elapsed Time : ", (end_time - start_time))
# Stop the SparkSession
spark.stop()
