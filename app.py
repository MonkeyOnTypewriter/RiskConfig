import pandas as pd
from flask import Flask, jsonify, render_template, request, redirect
import logging
from db import initialize_database, get_connection, close_connection
import requests

#log = logging.getLogger('werkzeug')
#log.setLevel(logging.ERROR)

app = Flask(__name__)

@app.teardown_appcontext
def teardown_processs(exception):
    close_connection(exception)


@app.route('/')
def hello_world():
    return render_template('home.html')

@app.route('/channels/<channel_id>/change_configuration', methods=['POST'])
def change_channel_configuration(channel_id):
    configuration_id=request.form['configuration_id']
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute('''
        INSERT INTO channel_configuration (channel_id, configuration_id)
        VALUES (?,?)
    ''', (channel_id, configuration_id))
    connection.commit()
    return redirect(f'/channels/{channel_id}')


@app.route('/channels/<channel_id>/change_configuration', methods=['GET'])
def channel_configuration_form(channel_id):
    cursor = get_connection().cursor()
    cursor.execute('''
        SELECT id,
            name
        FROM configuration
    ''')
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]
    result = [dict(zip(columns,row)) for row in rows]
    return render_template('choose_configuration.html', configurations=result)


@app.route('/configurations/<configuration_id>/scorecard', methods=['GET'])
def get_scorecard_from_configuration(configuration_id):
    cursor = get_connection().cursor()
    cursor.execute('''
        SELECT scorecard.name
        FROM configuration
        JOIN scorecard ON configuration.scorecard_id = scorecard.id
        WHERE configuration.id = ?
    ''',(configuration_id))
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]
    result = [dict(zip(columns,row)) for row in rows]
    return jsonify(result)




@app.route('/configurations/create', methods=['POST'])
def write_config():
    name = request.form["name"]
    scorecard_id=request.form["scorecard_id"]
    linetype_id=request.form["linetype_id"]
    interesttype_id=request.form["interesttype_id"]
    discounttype_id=request.form["discounttype_id"]
    connection=get_connection()
    cursor= connection.cursor()
    cursor.execute('''
        INSERT INTO configuration (name, scorecard_id, linetype_id, interesttype_id, discounttype_id)
        VALUES (?,?,?,?,?)
    ''', (name, scorecard_id, linetype_id, interesttype_id, discounttype_id))
    connection.commit()
    return redirect('/configurations')
    


@app.route('/configurations/create', methods=['GET'])
def show_config_form():

    cursor= get_connection().cursor()
    cursor.execute('''
        SELECT id,
        name
        FROM scorecard
    ''')
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]
    scorecard_result = [dict(zip(columns,row)) for row in rows]

    cursor= get_connection().cursor()
    cursor.execute('''
        SELECT id,
        name
        FROM linetype
    ''')
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]
    linetype_result = [dict(zip(columns,row)) for row in rows]

    cursor= get_connection().cursor()
    cursor.execute('''
        SELECT id,
        name
        FROM discounttype
    ''')
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]
    discounttype_result = [dict(zip(columns,row)) for row in rows]

    cursor= get_connection().cursor()
    cursor.execute('''
        SELECT id,
        name
        FROM interesttype
    ''')
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]
    interesttype_result = [dict(zip(columns,row)) for row in rows]

    return render_template('create_configuration.html', scorecard_response=scorecard_result, linetype_response=linetype_result, interesttype_response=interesttype_result, discounttype_response=discounttype_result)



@app.route('/configurations')
def show_all_configurations():
    cursor = get_connection().cursor()
    cursor.execute('''
        SELECT id,
            name
        FROM configuration
    ''')
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]
    result = [dict(zip(columns,row)) for row in rows]
    return render_template('configurations.html', configurations=result)

@app.route('/configurations/<configuration_id>')
def configuration_detail(configuration_id):
    cursor = get_connection().cursor()
    cursor.execute('''
        SELECT configuration.id,
            configuration.name as configuration_name,
            linetype.name as linetype_name,
            discounttype.name as discounttype_name,
            interesttype.name as interesttype_name
        FROM configuration
        JOIN linetype ON linetype.id = configuration.linetype_id
        JOIN discounttype ON discounttype.id = configuration.discounttype_id
        JOIN interesttype ON interesttype.id = configuration.interesttype_id
        WHERE configuration.id = ?          
    ''', (configuration_id))
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]
    result = [dict(zip(columns,row)) for row in rows]
    config = result[0]
    config_tiers = get_configuration_tiers(configuration_id)
    return render_template('configuration_detail.html', configuration=config, configuration_tiers=config_tiers.json)

@app.route('/channels')
def show_all_channels():
    cursor = get_connection().cursor()
    cursor.execute('''
        SELECT id,
            name,
            retailer,
            online
        FROM channel
    ''')
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]
    result = [dict(zip(columns,row)) for row in rows]
    return render_template('channels.html', channels=result)

@app.route('/channels/<channel_id>')
def channel_detail(channel_id):
    cursor = get_connection().cursor()
    cursor.execute('''
        SELECT id,
            name,
            retailer,
            online
        FROM channel
        WHERE id = ?
    ''', (channel_id))
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]
    result = [dict(zip(columns,row)) for row in rows]
    return render_template('channel_detail.html', channel=result[0])

@app.route('/channels/<channel_id>/configurations')
def channel_configurations(channel_id):
    cursor = get_connection().cursor()
    cursor.execute('''
        SELECT channel_configuration.id,
            channel_configuration.create_datetime,
            configuration.id AS configuration_id,
            configuration.name AS configuration_name
        FROM channel_configuration
        JOIN configuration ON configuration.id = channel_configuration.configuration_id
        WHERE channel_configuration.channel_id = ?
    ''', (channel_id))
    channel_configs = cursor.fetchall()
    columns = [description[0] for description in cursor.description]
    channel_configs = [dict(zip(columns,row)) for row in channel_configs]

    cursor.execute('''
        SELECT id,
            name,
            retailer,
            online
        FROM channel
        WHERE id = ?
    ''', (channel_id))
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]
    result = [dict(zip(columns,row)) for row in rows]

    return render_template('channel_configurations.html', channel= result[0], channel_configurations=channel_configs)

@app.route('/channels/<channel_id>/configurations/<configration_id>', methods=['POST'])
def activate_configuration(channel_id):
    cursor = get_connection().cursor()
    cursor.execute('''
        SELECT id,
            name,
            retailer,
            online
        FROM channel
        WHERE id = ?
    ''', (channel_id))
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]
    result = [dict(zip(columns,row)) for row in rows]
    return render_template('channel_detail.html', channel=result[0])

@app.route('/linetype/<linetype_id>/tiers')
def get_linetype_tiers(linetype_id):
    cursor = get_connection().cursor()
    cursor.execute('''
        SELECT tier,
            line
        FROM line_by_tier
        WHERE id=?
    ''', (linetype_id))
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]
    result = [dict(zip(columns,row)) for row in rows]
    return jsonify(result)

@app.route('/discounttype/<discounttype_id>/tiers')
def get_discounttype_tiers(discounttype_id):
    cursor = get_connection().cursor()
    cursor.execute('''
        SELECT tier,
            discount
        FROM discount_by_tier
        WHERE id=?
    ''', (discounttype_id))
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]
    result = [dict(zip(columns,row)) for row in rows]
    return jsonify(result)

@app.route('/interesttype/<interesttype_id>/tiers')
def get_interesttype_tiers(interesttype_id):
    cursor = get_connection().cursor()
    cursor.execute('''
        SELECT tier,
            interest
        FROM interest_by_tier
        WHERE id=?
    ''', (interesttype_id))
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]
    result = [dict(zip(columns,row)) for row in rows]
    return jsonify(result)

@app.route('/configuration/<configuration_id>/tiers')
def get_configuration_tiers(configuration_id):
    cursor = get_connection().cursor()
    cursor.execute('''
        WITH config AS (
            SELECT linetype_id,
            discounttype_id,
            interesttype_id
            FROM configuration
            WHERE id=?
        )
        SELECT 
            lines.tier,
            line,
            discount,
            interest
            FROM config
            JOIN line_by_tier AS lines ON lines.id = config.linetype_id
            JOIN discount_by_tier AS discounts ON discounts.id = config.discounttype_id AND lines.tier=discounts.tier
            JOIN interest_by_tier AS interests ON interests.id = config.discounttype_id AND lines.tier=interests.tier
        ;  
    ''', (configuration_id))
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]
    result = [dict(zip(columns,row)) for row in rows]
    return jsonify(result)
    

if __name__ == '__main__':
    initialize_database()
    app.run()
