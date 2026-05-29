create database project;

use project;

-- Create the users table
CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    login_id VARCHAR(100) NOT NULL,
    password VARCHAR(255) NOT NULL,
    confirm_password VARCHAR(255) NOT NULL,
    role ENUM('carrier', 'forwarder') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create the user_info table
CREATE TABLE user_info (
    user_info_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    account_type ENUM('company', 'privatePerson') NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL,
    mobile VARCHAR(15) NOT NULL,
    date_of_birth DATE NOT NULL,
    address_line_1 VARCHAR(255) NOT NULL,
    address_line_2 VARCHAR(255),
    city VARCHAR(100),
    state VARCHAR(100),
    country VARCHAR(100),
    profile_picture_path VARCHAR(255),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE ContactUs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL,
    phone VARCHAR(15),
    message TEXT NOT NULL,
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE freight_details (
    transport_id INT AUTO_INCREMENT PRIMARY KEY,
    transport_title VARCHAR(255) NOT NULL,
    from_city VARCHAR(100) ,
    to_city VARCHAR(100) ,
    transport_quantity INT NOT NULL,
    pickup_date DATE NOT NULL,
    delivery_date DATE NOT NULL,
    date_of_publishing DATE NOT NULL,
    pickup_country VARCHAR(100) ,
    delivery_country VARCHAR(100) ,
    length_cm DECIMAL(10, 2) NOT NULL,
    width_cm DECIMAL(10, 2) NOT NULL,
    height_cm DECIMAL(10, 2) NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    transport_weight_kg DECIMAL(10, 2) NOT NULL,
    pickup_address TEXT NOT NULL,
    drop_address TEXT NOT NULL,
    transport_image VARCHAR(255),
    description TEXT,
    archive varchar(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
	user_id int,
    foreign key(user_id) references users(user_id) on delete cascade
);

show tables;
    
CREATE TABLE offers(
    offer_id INT AUTO_INCREMENT PRIMARY KEY,             -- Unique ID for each freight request
    image_path VARCHAR(255),                       -- Path to the uploaded image
    freight_title VARCHAR(255) NOT NULL,           -- Title of the freight
    publish_date DATE NOT NULL,                    -- Date of publication
    requester_name VARCHAR(255) NOT NULL,          -- Name of the person requesting
    email VARCHAR(255) NOT NULL,            -- Email of the requester
    contact_number VARCHAR(15) NOT NULL,           -- Contact number of the requester
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    message text,
    transport_id int,
    user_id INT,
	FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    foreign key(transport_id) references freight_details(transport_id) on delete cascade-- Record creation timestamp
);

select * from users;
select * from user_info;
select * from freight_details;
show tables;

desc users;
alter table users add column confirm_password VARCHAR(255) NOT NULL;
alter table offers add column message text;

select * from offers;
desc offers;

select * from user_info;
select * from users;

ALTER TABLE offers
ADD COLUMN user_id INT,
ADD CONSTRAINT fk_user_id FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE;

ALTER TABLE offers
MODIFY freight_title VARCHAR(255),
MODIFY publish_date DATE,
MODIFY requester_name VARCHAR(255),
MODIFY email VARCHAR(255),
MODIFY contact_number VARCHAR(15);

-- Step 1: Drop the UNIQUE constraint for the 'email' column
ALTER TABLE user_info
DROP column email;

-- Step 2: Modify the column (if needed, without UNIQUE constraint)
ALTER TABLE user_info
add column email VARCHAR(255) after full_name;

desc user_info;

drop table users;
drop table offers;
drop table freight_details;
drop table user_info;
drop table ContactUs;

delete from freight_details;

select * from freight_details;