-- SCI Connect SQLite initial schema snapshot
-- Generated from SQLAlchemy ORM definitions

CREATE TABLE activities (
	id INTEGER NOT NULL, 
	owner_id INTEGER NOT NULL, 
	title VARCHAR(220), 
	activity_type VARCHAR(90), 
	club_id INTEGER, 
	start_date VARCHAR(16), 
	end_date VARCHAR(16), 
	in_charge VARCHAR(180), 
	social_url TEXT, 
	evidence_url TEXT, 
	community VARCHAR(100), 
	external_fund FLOAT, 
	own_fund FLOAT, 
	beneficiaries INTEGER, 
	description TEXT, 
	custom_values TEXT, 
	status VARCHAR(30), 
	is_public BOOLEAN, 
	classification VARCHAR(12), 
	is_3zero BOOLEAN, 
	dd_remark TEXT, 
	complete_followup VARCHAR(100), 
	dvca_plan VARCHAR(100), 
	university_plan VARCHAR(100), 
	shift VARCHAR(100), 
	academic_year VARCHAR(25), 
	upcoming_id INTEGER, 
	version INTEGER, 
	created_at VARCHAR(35), 
	submitted_at VARCHAR(35), 
	approved_at VARCHAR(35), 
	updated_at VARCHAR(35), 
	PRIMARY KEY (id), 
	FOREIGN KEY(owner_id) REFERENCES users (id), 
	FOREIGN KEY(club_id) REFERENCES clubs (id), 
	UNIQUE (upcoming_id), 
	FOREIGN KEY(upcoming_id) REFERENCES upcoming (id)
);

CREATE TABLE attachments (
	id INTEGER NOT NULL, 
	activity_id INTEGER NOT NULL, 
	kind VARCHAR(50), 
	name VARCHAR(230), 
	path VARCHAR(200), 
	mime VARCHAR(150), 
	size INTEGER, 
	created_at VARCHAR(35), 
	PRIMARY KEY (id), 
	FOREIGN KEY(activity_id) REFERENCES activities (id)
);

CREATE TABLE audit (
	id INTEGER NOT NULL, 
	user_id INTEGER, 
	action VARCHAR(120) NOT NULL, 
	entity VARCHAR(100), 
	entity_id VARCHAR(100), 
	details TEXT, 
	created_at VARCHAR(35), 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE clubs (
	id INTEGER NOT NULL, 
	name VARCHAR(150) NOT NULL, 
	club_code VARCHAR(100) NOT NULL, 
	cluster VARCHAR(60) NOT NULL, 
	advisor VARCHAR(160), 
	model TEXT, 
	summary TEXT, 
	logo VARCHAR(250), 
	active BOOLEAN, 
	public BOOLEAN, 
	created_at VARCHAR(35), 
	PRIMARY KEY (id), 
	UNIQUE (name), 
	UNIQUE (club_code)
);

CREATE TABLE custom_fields (
	id INTEGER NOT NULL, 
	label VARCHAR(140) NOT NULL, 
	field_key VARCHAR(100) NOT NULL, 
	field_type VARCHAR(30) NOT NULL, 
	required BOOLEAN, 
	visible BOOLEAN, 
	editable BOOLEAN, 
	active BOOLEAN, 
	section VARCHAR(100), 
	options TEXT, 
	sort_order INTEGER, 
	created_at VARCHAR(35), 
	PRIMARY KEY (id), 
	UNIQUE (field_key)
);

CREATE TABLE dropdown_options (
	id INTEGER NOT NULL, 
	category VARCHAR(60) NOT NULL, 
	value VARCHAR(140) NOT NULL, 
	active BOOLEAN, 
	sort_order INTEGER, 
	PRIMARY KEY (id), 
	UNIQUE (category, value)
);

CREATE TABLE login_sessions (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	token_hash VARCHAR(64), 
	csrf VARCHAR(64), 
	created_at VARCHAR(35), 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE memberships (
	id INTEGER NOT NULL, 
	club_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	role VARCHAR(50), 
	active BOOLEAN, 
	PRIMARY KEY (id), 
	UNIQUE (club_id, user_id), 
	FOREIGN KEY(club_id) REFERENCES clubs (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE notifications (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	title VARCHAR(220) NOT NULL, 
	body TEXT, 
	href VARCHAR(250), 
	seen BOOLEAN, 
	created_at VARCHAR(35), 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE settings (
	"key" VARCHAR(70) NOT NULL, 
	value TEXT NOT NULL, 
	PRIMARY KEY ("key")
);

CREATE TABLE upcoming (
	id INTEGER NOT NULL, 
	club_id INTEGER NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	expected_date VARCHAR(16), 
	description TEXT, 
	public BOOLEAN, 
	created_at VARCHAR(35), 
	PRIMARY KEY (id), 
	FOREIGN KEY(club_id) REFERENCES clubs (id)
);

CREATE TABLE users (
	id INTEGER NOT NULL, 
	name VARCHAR(180) NOT NULL, 
	email VARCHAR(200) NOT NULL, 
	student_id VARCHAR(60), 
	role VARCHAR(30) NOT NULL, 
	password_hash VARCHAR(250) NOT NULL, 
	active BOOLEAN, 
	created_at VARCHAR(35), 
	PRIMARY KEY (id)
);

CREATE TABLE workflow (
	id INTEGER NOT NULL, 
	activity_id INTEGER NOT NULL, 
	user_id INTEGER, 
	action VARCHAR(50) NOT NULL, 
	comment TEXT, 
	snapshot TEXT, 
	created_at VARCHAR(35), 
	PRIMARY KEY (id), 
	FOREIGN KEY(activity_id) REFERENCES activities (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_activities_club_id ON activities (club_id);

CREATE INDEX ix_activities_owner_id ON activities (owner_id);

CREATE INDEX ix_activities_status ON activities (status);

CREATE INDEX ix_activity_year_type ON activities (academic_year, activity_type);

CREATE INDEX ix_attachments_activity_id ON attachments (activity_id);

CREATE INDEX ix_dropdown_options_category ON dropdown_options (category);

CREATE UNIQUE INDEX ix_login_sessions_token_hash ON login_sessions (token_hash);

CREATE INDEX ix_notifications_user_id ON notifications (user_id);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE INDEX ix_workflow_activity_id ON workflow (activity_id);
