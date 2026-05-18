import pymysql
conn = pymysql.connect(host='localhost', port=3306, user='root', password='ait856Keeper', db='ait_keeper')
cursor = conn.cursor()
cursor.execute("ALTER TABLE documents MODIFY COLUMN file_type ENUM('pdf', 'excel', 'markdown', 'text', 'word', 'other')")
conn.commit()
print('Success')
conn.close()
