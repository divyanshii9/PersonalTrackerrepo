# Oracle vs SQLite: Implementation Differences

The Personal Expense Tracker project uses SQLite for database creation, data storage and SQL-based analysis. If the project were implemented using Oracle Database, certain SQL syntax, data types and database connection methods would need to be modified.

### 1. Data Type Differences

| SQLite      | Oracle        | Purpose                |
| ----------- | ------------- | ---------------------- |
| INTEGER     | NUMBER        | Integer values and IDs |
| REAL        | NUMBER(10,2)  | Financial amounts      |
| TEXT        | VARCHAR2(255) | Text-based data        |
| TEXT (Date) | DATE          | Date storage           |

### 2. Primary Key Differences

In SQLite, an INTEGER PRIMARY KEY automatically generates an ID when a value is not supplied.

In Oracle, an identity column can be used:

```sql
Category_ID NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY
```

### 3. Table Creation

SQLite supports:

```sql
CREATE TABLE IF NOT EXISTS Categories (
    Category_ID INTEGER PRIMARY KEY,
    Category_Name TEXT NOT NULL UNIQUE
);
```

In Oracle, the equivalent table definition would be:

```sql
CREATE TABLE Categories (
    Category_ID NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    Category_Name VARCHAR2(255) NOT NULL UNIQUE
);
```

### 4. SQL Query Differences

| Operation         | SQLite           | Oracle                  |
| ----------------- | ---------------- | ----------------------- |
| Limit records     | LIMIT 1          | FETCH FIRST 1 ROW ONLY  |
| Extract month     | SUBSTR(Date,1,7) | TO_CHAR(Date,'YYYY-MM') |
| Date storage      | TEXT             | DATE                    |
| Null handling     | COALESCE()       | COALESCE()              |
| Conditional logic | CASE             | CASE                    |
| Window function   | LAG()            | LAG()                   |
| String data type  | TEXT             | VARCHAR2                |

### 5. Date Handling

In SQLite, dates can be stored as text in YYYY-MM-DD format.

In Oracle, dates are generally stored using the DATE data type.

Date values can be converted using:

```sql
TO_DATE('2025-01-15', 'YYYY-MM-DD')
```

Monthly grouping can be performed using:

```sql
TO_CHAR(Date, 'YYYY-MM')
```

### 6. Database Connection Differences

The Python SQLite implementation uses:

```python
import sqlite3

connection = sqlite3.connect("expense_tracker.db")
```

For Oracle, a Python Oracle database driver such as `oracledb` would be used:

```python
import oracledb

connection = oracledb.connect(
    user="username",
    password="password",
    dsn="localhost:1521/XEPDB1"
)
```

The database connection, SQL execution and data-loading methods would need to be adapted accordingly.

### 7. Foreign Key Constraints

SQLite requires foreign key enforcement to be enabled through:

```sql
PRAGMA foreign_keys = ON;
```

Oracle enforces declared foreign key constraints through its database constraint system, so this PRAGMA statement is not required.

### Conclusion

SQLite and Oracle support most common SQL operations, including JOIN, GROUP BY, CASE expressions and window functions such as LAG. However, differences in data types, date handling, primary key generation, query syntax and database connectivity must be considered when migrating the Personal Expense Tracker project from SQLite to Oracle.
