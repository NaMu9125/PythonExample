from pyspark.sql import SparkSession
import time

start_time = time.time()
logFile = "README.md"  # Should be some file on your system
spark = SparkSession.builder.appName("SimpleApp").getOrCreate()
logData = spark.read.text(logFile).cache()

numAs = logData.filter(logData.value.contains('a')).count()
numBs = logData.filter(logData.value.contains('b')).count()

print("Lines with a: %i, lines with b: %i" % (numAs, numBs))
end_time = time.time()
print("ElepsedTime: ", round((end_time - start_time), 2))
spark.stop()
