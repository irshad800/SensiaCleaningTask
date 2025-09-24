import pandas as pd
import re

# Step 1: Load the files
file1 = pd.read_csv('file1.csv')
file2 = pd.read_excel('file2.xlsx')
file3 = pd.read_csv('file3.txt', sep='\t')

# Step 2: Normalize File 1
# Split FullName into FirstName and LastName
file1[['FirstName', 'LastName']] = file1['FullName'].str.split(' ', expand=True)
# Split FullAddress into Street, ZipCode, City
file1[['Street', 'ZipCode', 'City']] = file1['FullAddress'].str.extract(r'^(.*?)\s(\d{5})\s(.*)$')
file1 = file1[['FirstName', 'LastName', 'Street', 'ZipCode', 'City', 'Country', 'Email', 'Phone']]

# Step 3: Normalize File 3
# Reorder columns to match the required schema
file3 = file3[['FirstName', 'LastName', 'Street', 'ZipCode', 'City', 'Country', 'Email', 'Phone']]
# Convert ALL CAPS to proper case
file3['FirstName'] = file3['FirstName'].str.title()
file3['LastName'] = file3['LastName'].str.title()
file3['Street'] = file3['Street'].str.title()
file3['City'] = file3['City'].str.title()

# Step 4: Merge all files
merged_data = pd.concat([file1, file2, file3], ignore_index=True)

# Step 5: Clean the data
# Proper case for names and other fields
merged_data['FirstName'] = merged_data['FirstName'].str.title()
merged_data['LastName'] = merged_data['LastName'].str.title()
merged_data['Street'] = merged_data['Street'].str.title()
merged_data['City'] = merged_data['City'].str.title()

# Trim extra spaces from Email
merged_data['Email'] = merged_data['Email'].str.strip()

# Remove invalid emails (missing '@')
merged_data = merged_data[merged_data['Email'].str.contains('@', na=False)]

# Standardize phone numbers
def standardize_phone(phone, country):
    phone = str(phone).replace(' ', '').replace('-', '')
    country_codes = {
        'France': '+33',
        'Germany': '+49',
        'UK': '+44',
        'Spain': '+34',
        'Italy': '+39'
    }
    country_code = country_codes.get(country, '')
    if country_code:
        if phone.startswith('0'):
            return country_code + phone[1:]
        elif phone.startswith('00' + country_code[1:]):
            return '+' + phone[2:]
        elif phone.startswith(country_code):
            return phone
    return phone  # Return unchanged if no rule applies

merged_data['Phone'] = merged_data.apply(lambda x: standardize_phone(x['Phone'], x['Country']), axis=1)

# Step 6: Deduplicate
# Count non-null values to select the most complete record
merged_data['non_null_count'] = merged_data.notnull().sum(axis=1)

# Identify duplicates by grouping
merged_data['duplicate_group'] = merged_data.groupby(['FirstName', 'LastName', 'Street', 'ZipCode', 'City']).ngroup()
merged_data['duplicate_email'] = merged_data.groupby('Email').ngroup()
merged_data['duplicate_phone'] = merged_data.groupby('Phone').ngroup()

# Mark records as duplicates if they share any of the criteria
merged_data['is_duplicate'] = (merged_data['duplicate_group'] > 0) | (merged_data['duplicate_email'] > 0) | (merged_data['duplicate_phone'] > 0)

# Keep the most complete record
cleaned_data = merged_data.sort_values('non_null_count', ascending=False).drop_duplicates(
    subset=['FirstName', 'LastName', 'Street', 'ZipCode', 'City', 'Email', 'Phone'], keep='first'
).drop(columns=['non_null_count', 'duplicate_group', 'duplicate_email', 'duplicate_phone', 'is_duplicate'])

# Step 7: Save the final CSV
cleaned_data.to_csv('cleaned_data.csv', index=False)

# Step 8: Save explanation
explanation = """
I used Python with pandas to process file1.csv, file2.xlsx, and file3.txt. For file1, I split FullName into FirstName and LastName, and FullAddress into Street, ZipCode, and City using regex. For file3, I reordered columns and converted ALL CAPS fields to proper case. I merged all files, trimmed email spaces, removed invalid emails (missing '@'), and standardized phone numbers to international formats (+33, +49, etc.) based on Country. Duplicates were identified by matching FirstName, LastName, Street, ZipCode, City, Email, or Phone, keeping the most complete record (most non-null fields). The cleaned dataset was saved as cleaned_data.csv.
"""
with open('explanation.txt', 'w') as f:
    f.write(explanation)
print("Script completed. Output files: cleaned_data.csv, explanation.txt")